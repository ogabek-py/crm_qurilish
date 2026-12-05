"""Run with the migration role after upgrade; never interpolate a SQL identifier."""
import os

import psycopg
from psycopg import sql

from app.core.config import settings

with psycopg.connect(settings().database_url.get_secret_value().replace(
    "postgresql+psycopg://", "postgresql://", 1
)) as connection:
    connection.execute(sql.SQL(
        "REVOKE INSERT, UPDATE, DELETE ON alembic_version FROM {}"
    ).format(sql.Identifier(os.environ.get("DB_APP_ROLE", "crm_app"))))
