from typing import Annotated

from fastapi import Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.core.db import SessionDep
from app.modules.auth.service import require_permission
from app.modules.catalog.models import Apartment, Complex
from app.modules.catalog.schemas import ApartmentInput, ApartmentPatch, ComplexInput
from app.modules.users.models import Audit, User

AdminDep = Annotated[User, Depends(require_permission("inventory:write"))]


async def find(session, model, item_id, company_id):
    item = (
        await session.exec(
            select(model)
            .where(model.id == item_id, model.company_id == company_id)
            .with_for_update()
        )
    ).first()
    if item is None:
        raise HTTPException(404, "Obyekt topilmadi")
    return item


async def save(session, item, user, action, *, delete=False):
    try:
        if delete:
            await session.delete(item)
        else:
            session.add(item)
        await session.flush()
        session.add(
            Audit(
                company_id=user.company_id,
                actor_id=user.id,
                action=action,
                resource_id=item.id,
            )
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            409, "Bog‘langan yozuv mavjud yoki qiymat takrorlangan"
        ) from None
    if not delete:
        await session.refresh(item)
    return item


async def complexes(
    user: AdminDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return (
        await session.exec(
            select(Complex)
            .where(Complex.company_id == user.company_id)
            .order_by(Complex.id)
            .offset(offset)
            .limit(limit)
        )
    ).all()


async def create_complex(data: ComplexInput, user: AdminDep, session: SessionDep):
    return await save(
        session,
        Complex(company_id=user.company_id, **data.model_dump()),
        user,
        "complex.created",
    )


async def complex_detail(item_id: int, user: AdminDep, session: SessionDep):
    return await find(session, Complex, item_id, user.company_id)


async def replace_complex(
    item_id: int, data: ComplexInput, user: AdminDep, session: SessionDep
):
    item = await find(session, Complex, item_id, user.company_id)
    item.name = data.name
    return await save(session, item, user, "complex.updated")


async def delete_complex(item_id: int, user: AdminDep, session: SessionDep):
    await save(
        session,
        await find(session, Complex, item_id, user.company_id),
        user,
        "complex.deleted",
        delete=True,
    )
    return Response(status_code=204)


async def apartments(
    user: AdminDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return (
        await session.exec(
            select(Apartment)
            .where(Apartment.company_id == user.company_id)
            .order_by(Apartment.id)
            .offset(offset)
            .limit(limit)
        )
    ).all()


async def create_apartment(data: ApartmentInput, user: AdminDep, session: SessionDep):
    await find(session, Complex, data.complex_id, user.company_id)
    return await save(
        session,
        Apartment(company_id=user.company_id, **data.model_dump()),
        user,
        "apartment.created",
    )


async def apartment_detail(item_id: int, user: AdminDep, session: SessionDep):
    return await find(session, Apartment, item_id, user.company_id)


async def edit_apartment(
    item_id: int, data: ApartmentPatch, user: AdminDep, session: SessionDep
):
    item = await find(session, Apartment, item_id, user.company_id)
    values = data.model_dump(exclude_unset=True)
    if not values or any((value is None for value in values.values())):
        raise HTTPException(422, "Kamida bitta bo‘sh bo‘lmagan maydon kerak")
    if item.availability != "available":
        raise HTTPException(409, "Bron yoki sotilgan xonadonni tahrirlab bo‘lmaydi")
    for key, value in values.items():
        setattr(item, key, value)
    return await save(session, item, user, "apartment.updated")


async def delete_apartment(item_id: int, user: AdminDep, session: SessionDep):
    item = await find(session, Apartment, item_id, user.company_id)
    if item.availability != "available":
        raise HTTPException(409, "Bron yoki sotilgan xonadonni o‘chirib bo‘lmaydi")
    await save(session, item, user, "apartment.deleted", delete=True)
    return Response(status_code=204)
