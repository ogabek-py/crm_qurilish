from datetime import timedelta
from typing import Annotated
from uuid import uuid4

import jwt
from fastapi import Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from app.core.clock import now
from app.core.config import settings
from app.core.db import SessionDep
from app.core.security import (
    decode_refresh,
    dummy_hash,
    passwords,
    token_pair,
    unauthorized,
)
from app.modules.auth.models import RefreshSession
from app.modules.auth.schemas import RefreshRequest
from app.modules.users.models import User

oauth = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def current_user(
    token: Annotated[str, Depends(oauth)], session: SessionDep
) -> User:
    try:
        claims = jwt.decode(
            token,
            settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            audience="crm-api",
            issuer="construction-crm",
            options={"require": ["sub", "exp", "iat", "iss", "aud", "jti", "ver"]},
        )
        user = await session.get(User, int(claims["sub"]))
        if user is None or not user.active or claims["ver"] != user.credential_version:
            raise unauthorized()
        return user
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise unauthorized() from None


UserDep = Annotated[User, Depends(current_user)]
PERMISSIONS = {
    "admin": {
        "leads:read",
        "leads:write",
        "inventory:write",
        "users:manage",
        "audit:read",
    },
    "seller": {"leads:read", "leads:write"},
    "viewer": {"leads:read"},
}


def require_permission(permission: str):

    def check(user: UserDep):
        if permission not in PERMISSIONS.get(user.role, set()):
            raise HTTPException(403, "Bu amal uchun ruxsat yo‘q")
        return user

    return check


async def me(user: UserDep, session: SessionDep):
    from app.modules.catalog.models import Company

    company = await session.get(Company, user.company_id)
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "company_id": user.company_id,
        "company_slug": company.slug if company else None,
        "company_name": company.name if company else None,
        "permissions": sorted(PERMISSIONS[user.role]),
    }


def require_write(user: UserDep):
    if "leads:write" not in PERMISSIONS.get(user.role, set()):
        raise HTTPException(403, "Yozish ruxsati yo‘q")
    return user


WriterDep = Annotated[User, Depends(require_write)]


async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    response: Response,
):
    user = (
        await session.exec(select(User).where(User.username == form.username.lower()))
    ).first()
    if not 1 <= len(form.password) <= 128 or len(form.username) > 80:
        raise unauthorized()
    valid = await run_in_threadpool(
        passwords.verify, form.password, user.password_hash if user else dummy_hash
    )
    if not valid or user is None or (not user.active):
        raise unauthorized()
    login_session = RefreshSession(
        id=uuid4().hex, user_id=user.id, expires_at=now() + timedelta(days=7)
    )
    session.add(login_session)
    await session.flush()
    pair = token_pair(user, login_session)
    await session.commit()
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return pair


async def refresh(data: RefreshRequest, session: SessionDep, response: Response):
    claims = decode_refresh(data.refresh_token.get_secret_value())
    login_session = (
        await session.exec(
            select(RefreshSession)
            .where(RefreshSession.id == claims["sid"])
            .with_for_update()
        )
    ).first()
    if login_session is None or login_session.user_id != int(claims["sub"]):
        raise unauthorized()
    if login_session.revoked or login_session.expires_at <= now():
        raise unauthorized()
    user = await session.get(User, login_session.user_id)
    if user is None or not user.active or user.credential_version != claims["ver"]:
        raise unauthorized()
    if login_session.generation != claims["gen"]:
        login_session.revoked = True
        session.add(login_session)
        await session.commit()
        raise unauthorized()
    login_session.generation += 1
    session.add(login_session)
    await session.flush()
    pair = token_pair(user, login_session)
    await session.commit()
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return pair


async def logout_all(user: UserDep, session: SessionDep):
    user.credential_version += 1
    session.add(user)
    await session.commit()
