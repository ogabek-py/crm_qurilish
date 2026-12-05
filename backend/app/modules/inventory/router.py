from fastapi import APIRouter

from app.core.db import SessionDep
from app.modules.catalog.schemas import ApartmentRead
from app.modules.inventory import service
from app.modules.inventory.service import (
    AdminDep,
    ApartmentInput,
    ComplexInput,
    PriceChange,
)

router = APIRouter(prefix="/api/v1/crm/inventory", tags=["Inventory"])


@router.post("/complexes", status_code=201)
async def create_complex(data: ComplexInput, user: AdminDep, session: SessionDep):
    return await service.create_complex(data=data, user=user, session=session)


@router.post("/apartments", status_code=201, response_model=ApartmentRead)
async def create_apartment(data: ApartmentInput, user: AdminDep, session: SessionDep):
    return await service.create_apartment(data=data, user=user, session=session)


@router.patch("/apartments/{apartment_id}/price", response_model=ApartmentRead)
async def change_price(
    apartment_id: int, data: PriceChange, user: AdminDep, session: SessionDep
):
    return await service.change_price(
        apartment_id=apartment_id, data=data, user=user, session=session
    )
