from typing import Annotated

from fastapi import APIRouter, Query

from app.core.db import SessionDep
from app.modules.auth.service import UserDep
from app.modules.users import service
from app.modules.users.service import UserCreate

router = APIRouter(prefix="/api/v1/crm", tags=["CRM"])


@router.post("/users", status_code=201)
async def create_user(data: UserCreate, user: UserDep, session: SessionDep):
    return await service.create_user(data=data, user=user, session=session)


@router.get("/users")
async def users(
    user: UserDep, session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 20
):
    return await service.users(user=user, session=session, limit=limit)


@router.get("/audit")
async def audit(
    user: UserDep, session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 20
):
    return await service.audit(user=user, session=session, limit=limit)


@router.post("/users/{user_id}/deactivate", status_code=204)
async def deactivate(user_id: int, user: UserDep, session: SessionDep):
    return await service.deactivate(user_id=user_id, user=user, session=session)
