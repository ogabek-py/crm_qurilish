from contextlib import asynccontextmanager

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import settings
from app.core.db import engine
from app.core.observability import install
from app.modules.auth.router import router as auth_router
from app.modules.catalog.router import router as catalog_router
from app.modules.inventory.router import router as inventory_router
from app.modules.leads.router import router as leads_router
from app.modules.public.router import router as public_router
from app.modules.users.router import router as users_router


@asynccontextmanager
async def lifespan(app):
    yield
    await engine().dispose()


app = FastAPI(title="Construction CRM", version="3.1.0", lifespan=lifespan)
for router in (
    auth_router,
    users_router,
    catalog_router,
    leads_router,
    inventory_router,
    public_router,
):
    app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    try:
        async with engine().connect() as connection:
            await connection.execute(text("SELECT id FROM companies LIMIT 1"))
            revision = await connection.scalar(
                text("SELECT version_num FROM alembic_version")
            )
            expected = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
            if revision != expected:
                raise ValueError("Migrations incomplete")
    except Exception:
        raise HTTPException(
            503, "Database unavailable or migrations incomplete"
        ) from None
    return {"status": "ready"}


app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings().allowed_hosts)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings().cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
install(app)
