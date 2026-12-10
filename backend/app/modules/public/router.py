from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.core.db import SessionDep
from app.modules.catalog.schemas import (
    ApartmentRead,
    ComplexRead,
    LeadCreate,
    LeadReceipt,
    PublicCompanyRead,
)
from app.modules.public import service

router = APIRouter(prefix="/api/v1/companies/{slug}", tags=["Public"])


@router.get("/profil", response_model=PublicCompanyRead)
async def profile(slug: str, session: SessionDep) -> PublicCompanyRead:
    return await service.profile(slug=slug, session=session)


@router.get("/kvartiralar", response_model=list[ApartmentRead])
async def apartments(
    slug: str,
    session: SessionDep,
    complex_id: Annotated[int | None, Query(ge=1)] = None,
    rooms: Annotated[int | None, Query(ge=1, le=10)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ApartmentRead]:
    return await service.apartments(
        slug=slug,
        session=session,
        complex_id=complex_id,
        rooms=rooms,
        limit=limit,
        offset=offset,
    )


@router.get("/kvartiralar/{apartment_id}", response_model=ApartmentRead)
async def detail(
    slug: str, apartment_id: Annotated[int, Path(ge=1)], session: SessionDep
):
    return await service.detail(slug=slug, apartment_id=apartment_id, session=session)


@router.get("/majmualar", response_model=list[ComplexRead])
async def complexes(slug: str, session: SessionDep):
    return await service.complexes(slug=slug, session=session)


@router.post("/arizalar", response_model=LeadReceipt, status_code=201)
async def submit(slug: str, data: LeadCreate, session: SessionDep):
    return await service.submit(slug=slug, data=data, session=session)
