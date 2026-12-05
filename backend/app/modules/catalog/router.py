from typing import Annotated

from fastapi import APIRouter, Query

from app.core.db import SessionDep
from app.modules.catalog import service
from app.modules.catalog.schemas import ApartmentRead, ComplexRead
from app.modules.catalog.service import (
    AdminDep,
    ApartmentInput,
    ApartmentPatch,
    ComplexInput,
)

router = APIRouter(prefix="/api/v1/crm/catalog", tags=["Catalog CRUD"])


@router.get("/complexes", response_model=list[ComplexRead])
async def complexes(
    user: AdminDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await service.complexes(
        user=user, session=session, limit=limit, offset=offset
    )


@router.post("/complexes", response_model=ComplexRead, status_code=201)
async def create_complex(data: ComplexInput, user: AdminDep, session: SessionDep):
    return await service.create_complex(data=data, user=user, session=session)


@router.get("/complexes/{item_id}", response_model=ComplexRead)
async def complex_detail(item_id: int, user: AdminDep, session: SessionDep):
    return await service.complex_detail(item_id=item_id, user=user, session=session)


@router.put("/complexes/{item_id}", response_model=ComplexRead)
async def replace_complex(
    item_id: int, data: ComplexInput, user: AdminDep, session: SessionDep
):
    return await service.replace_complex(
        item_id=item_id, data=data, user=user, session=session
    )


@router.delete("/complexes/{item_id}", status_code=204)
async def delete_complex(item_id: int, user: AdminDep, session: SessionDep):
    return await service.delete_complex(item_id=item_id, user=user, session=session)


@router.get("/apartments", response_model=list[ApartmentRead])
async def apartments(
    user: AdminDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await service.apartments(
        user=user, session=session, limit=limit, offset=offset
    )


@router.post("/apartments", response_model=ApartmentRead, status_code=201)
async def create_apartment(data: ApartmentInput, user: AdminDep, session: SessionDep):
    return await service.create_apartment(data=data, user=user, session=session)


@router.get("/apartments/{item_id}", response_model=ApartmentRead)
async def apartment_detail(item_id: int, user: AdminDep, session: SessionDep):
    return await service.apartment_detail(item_id=item_id, user=user, session=session)


@router.patch("/apartments/{item_id}", response_model=ApartmentRead)
async def edit_apartment(
    item_id: int, data: ApartmentPatch, user: AdminDep, session: SessionDep
):
    return await service.edit_apartment(
        item_id=item_id, data=data, user=user, session=session
    )


@router.delete("/apartments/{item_id}", status_code=204)
async def delete_apartment(item_id: int, user: AdminDep, session: SessionDep):
    return await service.delete_apartment(item_id=item_id, user=user, session=session)
