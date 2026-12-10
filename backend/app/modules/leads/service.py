from datetime import timedelta
from typing import Annotated, Literal

from fastapi import HTTPException, Query
from sqlmodel import func, or_, select

from app.core.clock import now
from app.core.db import SessionDep
from app.modules.auth.service import UserDep, WriterDep
from app.modules.catalog.models import Apartment, Complex
from app.modules.leads.models import Lead, LeadNote
from app.modules.leads.schemas import (
    DashboardDay,
    DashboardRead,
    DashboardStage,
    DashboardStock,
    LeadNoteCreate,
    LeadNoteRead,
    LeadRead,
    StageChange,
)
from app.modules.users.models import Audit, User

STAGES = ("new", "contacted", "viewing", "won", "lost")
ALLOWED = {
    "new": {"contacted", "lost"},
    "contacted": {"viewing", "lost"},
    "viewing": {"won", "lost"},
    "won": set(),
    "lost": set(),
}


async def find_lead(session, user, lead_id, *, lock=False):
    query = select(Lead).where(Lead.id == lead_id, Lead.company_id == user.company_id)
    if lock:
        query = query.with_for_update()
    lead = (await session.exec(query)).first()
    if lead is None:
        raise HTTPException(404, "Ariza topilmadi")
    return lead


def _lead_read(lead, apartment_number, rooms, price_uzs, availability, complex_name):
    return LeadRead(
        id=lead.id,
        stage=lead.stage,
        full_name=lead.full_name,
        phone=lead.phone,
        apartment_id=lead.apartment_id,
        version=lead.version,
        source=lead.source,
        consent_at=lead.consent_at,
        apartment_number=apartment_number,
        rooms=rooms,
        price_uzs=price_uzs,
        availability=availability,
        complex_name=complex_name,
    )


def _lead_query(company_id):
    return (
        select(
            Lead,
            Apartment.number,
            Apartment.rooms,
            Apartment.price_uzs,
            Apartment.availability,
            Complex.name,
        )
        .join(
            Apartment,
            (Apartment.id == Lead.apartment_id)
            & (Apartment.company_id == Lead.company_id),
        )
        .join(
            Complex,
            (Complex.id == Apartment.complex_id)
            & (Complex.company_id == Apartment.company_id),
        )
        .where(Lead.company_id == company_id)
    )


async def leads(
    user: UserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    stage: Literal["new", "contacted", "viewing", "won", "lost"] | None = None,
    q: Annotated[str | None, Query(min_length=2, max_length=80)] = None,
):
    statement = _lead_query(user.company_id)
    if stage is not None:
        statement = statement.where(Lead.stage == stage)
    if q is not None:
        statement = statement.where(
            or_(
                Lead.full_name.contains(q, autoescape=True),
                Lead.phone.contains(q, autoescape=True),
            )
        )
    rows = (
        await session.exec(
            statement.order_by(Lead.id.desc()).offset(offset).limit(limit)
        )
    ).all()
    return [_lead_read(*row) for row in rows]


async def detail(lead_id: int, user: UserDep, session: SessionDep):
    row = (
        await session.exec(_lead_query(user.company_id).where(Lead.id == lead_id))
    ).first()
    if row is None:
        raise HTTPException(404, "Ariza topilmadi")
    return _lead_read(*row)


async def stage(lead_id: int, data: StageChange, user: WriterDep, session: SessionDep):
    lead = await find_lead(session, user, lead_id, lock=True)
    if lead.version != data.expected_version:
        raise HTTPException(409, "Versiya eskirgan; arizani qayta o‘qing")
    if data.stage != lead.stage and data.stage not in ALLOWED[lead.stage]:
        raise HTTPException(409, "Bosqich tartibi noto‘g‘ri")
    if data.stage == "won" and lead.stage != "won":
        raise HTTPException(409, "Sotuvni bron confirm orqali yakunlang")
    lead.stage = data.stage
    lead.version += 1
    session.add(lead)
    session.add(
        Audit(
            company_id=user.company_id,
            actor_id=user.id,
            action="lead.stage." + data.stage,
            resource_id=lead_id,
        )
    )
    await session.commit()
    await session.refresh(lead)
    return await detail(lead_id, user, session)


async def notes(
    lead_id: int,
    user: UserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    await find_lead(session, user, lead_id)
    rows = (
        await session.exec(
            select(LeadNote, User.username)
            .outerjoin(User, User.id == LeadNote.author_id)
            .where(
                LeadNote.company_id == user.company_id,
                LeadNote.lead_id == lead_id,
            )
            .order_by(LeadNote.id.desc())
            .limit(limit)
        )
    ).all()
    return [
        LeadNoteRead(
            id=note.id,
            lead_id=note.lead_id,
            author_id=note.author_id,
            author_username=username,
            kind=note.kind,
            body=note.body,
            created_at=note.created_at,
        )
        for note, username in rows
    ]


async def add_note(
    lead_id: int, data: LeadNoteCreate, user: WriterDep, session: SessionDep
):
    await find_lead(session, user, lead_id)
    body = " ".join(data.body.split())
    if not body:
        raise HTTPException(422, "Eslatma bo‘sh bo‘lmasin")
    note = LeadNote(
        company_id=user.company_id,
        lead_id=lead_id,
        author_id=user.id,
        kind=data.kind,
        body=body,
    )
    session.add(note)
    await session.flush()
    session.add(
        Audit(
            company_id=user.company_id,
            actor_id=user.id,
            action="lead.note.added",
            resource_id=lead_id,
        )
    )
    await session.commit()
    await session.refresh(note)
    return LeadNoteRead(
        id=note.id,
        lead_id=note.lead_id,
        author_id=note.author_id,
        author_username=user.username,
        kind=note.kind,
        body=note.body,
        created_at=note.created_at,
    )


async def dashboard(
    user: UserDep,
    session: SessionDep,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
):
    """Company-scoped aggregate. All figures share one period and one source."""
    end = now()
    start = end - timedelta(days=days - 1)
    rows = (
        await session.exec(
            select(Lead.stage, Lead.consent_at).where(
                Lead.company_id == user.company_id,
                Lead.consent_at >= start,
            )
        )
    ).all()
    counts = {stage: 0 for stage in STAGES}
    daily = {day.isoformat(): 0 for day in _date_range(start, days)}
    for lead_stage, consent_at in rows:
        counts[lead_stage] = counts.get(lead_stage, 0) + 1
        key = consent_at.date().isoformat()
        if key in daily:
            daily[key] += 1
    total = len(rows)
    stock = {
        row[0]: row[1]
        for row in (
            await session.exec(
                select(Apartment.availability, func.count())
                .where(Apartment.company_id == user.company_id)
                .group_by(Apartment.availability)
            )
        ).all()
    }
    complexes = (
        await session.exec(
            select(func.count())
            .select_from(Complex)
            .where(Complex.company_id == user.company_id)
        )
    ).one()
    return DashboardRead(
        period_days=days,
        from_date=start,
        to_date=end,
        generated_at=end,
        leads_total=total,
        leads_open=counts["new"] + counts["contacted"] + counts["viewing"],
        leads_won=counts["won"],
        leads_lost=counts["lost"],
        conversion_percent=round(counts["won"] * 100 / total, 1) if total else 0.0,
        stages=[DashboardStage(stage=stage, count=counts[stage]) for stage in STAGES],
        daily=[DashboardDay(date=day, count=count) for day, count in daily.items()],
        apartments=DashboardStock(
            available=stock.get("available", 0),
            reserved=stock.get("reserved", 0),
            sold=stock.get("sold", 0),
            total=sum(stock.values()),
        ),
        complexes=complexes,
    )


def _date_range(start, days):
    for index in range(days):
        yield (start + timedelta(days=index)).date()
