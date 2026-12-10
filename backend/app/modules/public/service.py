from typing import Annotated

from fastapi import HTTPException, Path, Query
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.core.db import SessionDep
from app.modules.catalog.models import Apartment, Company, Complex
from app.modules.catalog.schemas import ApartmentRead, LeadCreate, PublicCompanyRead
from app.modules.leads.models import Lead


async def company_id(session, slug):
    company = (await session.exec(select(Company).where(Company.slug == slug))).first()
    if company is None:
        raise HTTPException(404, "Kompaniya topilmadi")
    return company.id


async def profile(slug: str, session: SessionDep) -> PublicCompanyRead:
    company = (await session.exec(select(Company).where(Company.slug == slug))).first()
    if company is None:
        raise HTTPException(404, "Kompaniya topilmadi")
    return PublicCompanyRead(
        slug=company.slug,
        name=company.name,
        demo=company.slug.startswith("demo"),
    )


async def apartments(
    slug: str,
    session: SessionDep,
    complex_id: Annotated[int | None, Query(ge=1)] = None,
    rooms: Annotated[int | None, Query(ge=1, le=10)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ApartmentRead]:
    statement = select(Apartment).where(
        Apartment.company_id == await company_id(session, slug)
    )
    if complex_id is not None:
        statement = statement.where(Apartment.complex_id == complex_id)
    if rooms is not None:
        statement = statement.where(Apartment.rooms == rooms)
    items = (
        await session.exec(statement.order_by(Apartment.id).offset(offset).limit(limit))
    ).all()
    return [ApartmentRead.model_validate(item) for item in items]


async def detail(
    slug: str, apartment_id: Annotated[int, Path(ge=1)], session: SessionDep
):
    item = (
        await session.exec(
            select(Apartment).where(
                Apartment.id == apartment_id,
                Apartment.company_id == await company_id(session, slug),
            )
        )
    ).first()
    if item is None:
        raise HTTPException(404, "Xonadon topilmadi")
    return item


async def complexes(slug: str, session: SessionDep):
    return (
        await session.exec(
            select(Complex)
            .where(Complex.company_id == await company_id(session, slug))
            .order_by(Complex.id)
        )
    ).all()


async def submit(slug: str, data: LeadCreate, session: SessionDep):
    tenant = await company_id(session, slug)
    if data.request_key is not None:
        existing = (
            await session.exec(
                select(Lead).where(
                    Lead.company_id == tenant,
                    Lead.request_key == data.request_key,
                )
            )
        ).first()
        if existing is not None:
            return existing
    apartment = (
        await session.exec(
            select(Apartment).where(
                Apartment.id == data.apartment_id, Apartment.company_id == tenant
            )
        )
    ).first()
    if apartment is None:
        raise HTTPException(404, "Xonadon topilmadi")
    if apartment.availability != "available":
        raise HTTPException(409, "Xonadon mavjud emas")
    lead = Lead(company_id=tenant, **data.model_dump(exclude={"consent"}))
    session.add(lead)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        if data.request_key is not None:
            existing = (
                await session.exec(
                    select(Lead).where(
                        Lead.company_id == tenant,
                        Lead.request_key == data.request_key,
                    )
                )
            ).first()
            if existing is not None:
                return existing
        raise
    await session.refresh(lead)
    return lead
