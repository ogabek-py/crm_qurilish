from datetime import timedelta
from uuid import uuid4

import jwt
from fastapi import HTTPException
from pwdlib import PasswordHash

from app.core.clock import now
from app.core.config import settings
from app.modules.auth.models import RefreshSession
from app.modules.users.models import User

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash("not-a-user-password")


def issue(user, *, expires=None):
    return jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.credential_version,
            "iss": "construction-crm",
            "aud": "crm-api",
            "jti": uuid4().hex,
            "iat": now(),
            "exp": expires or now() + timedelta(minutes=settings().access_minutes),
        },
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def make_refresh(user: User, login_session: RefreshSession) -> str:
    return jwt.encode(
        {
            "sub": str(user.id),
            "sid": login_session.id,
            "gen": login_session.generation,
            "ver": user.credential_version,
            "iss": "construction-crm",
            "aud": "crm-refresh",
            "iat": now(),
            "exp": login_session.expires_at,
        },
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def decode_refresh(token: str) -> dict:
    try:
        claims = jwt.decode(
            token,
            settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            audience="crm-refresh",
            issuer="construction-crm",
            options={
                "require": ["sub", "sid", "gen", "ver", "iat", "exp", "iss", "aud"]
            },
        )
        if (
            not isinstance(claims["sid"], str)
            or len(claims["sid"]) != 32
            or type(claims["gen"]) is not int
            or (type(claims["ver"]) is not int)
            or (not isinstance(claims["sub"], str))
            or (not claims["sub"].isdigit())
        ):
            raise ValueError("invalid claims")
        return claims
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise unauthorized() from None


def token_pair(user: User, login_session: RefreshSession) -> dict:
    return {
        "access_token": issue(user),
        "refresh_token": make_refresh(user, login_session),
        "token_type": "bearer",
    }


def unauthorized():
    return HTTPException(
        401, "Kirish ma’lumoti yaroqsiz", headers={"WWW-Authenticate": "Bearer"}
    )
