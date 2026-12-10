from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.core.db import SessionDep
from app.modules.auth import service
from app.modules.auth.service import RefreshRequest, UserDep

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.get("/me")
async def me(user: UserDep, session: SessionDep):
    return await service.me(user=user, session=session)


@router.post("/login")
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    response: Response,
):
    return await service.login(form=form, session=session, response=response)


@router.post("/refresh")
async def refresh(data: RefreshRequest, session: SessionDep, response: Response):
    return await service.refresh(data=data, session=session, response=response)


@router.post("/logout-all", status_code=204)
async def logout_all(user: UserDep, session: SessionDep):
    return await service.logout_all(user=user, session=session)
