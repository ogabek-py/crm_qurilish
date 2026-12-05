from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.db import SessionDep
from app.modules.auth.service import UserDep, WriterDep
from app.modules.leads import service
from app.modules.leads.schemas import LeadRead, StageChange

router = APIRouter(prefix="/api/v1/crm", tags=["CRM"])


@router.get("/arizalar", response_model=list[LeadRead])
async def leads(
    user: UserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    stage: Literal["new", "contacted", "viewing", "won", "lost"] | None = None,
    q: Annotated[str | None, Query(min_length=2, max_length=80)] = None,
):
    return await service.leads(
        user=user, session=session, limit=limit, offset=offset, stage=stage, q=q
    )


@router.get("/arizalar/{lead_id}", response_model=LeadRead)
async def detail(lead_id: int, user: UserDep, session: SessionDep):
    return await service.detail(lead_id=lead_id, user=user, session=session)


@router.patch("/arizalar/{lead_id}/stage", response_model=LeadRead)
async def stage(lead_id: int, data: StageChange, user: WriterDep, session: SessionDep):
    return await service.stage(lead_id=lead_id, data=data, user=user, session=session)
