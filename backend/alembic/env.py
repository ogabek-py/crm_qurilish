from alembic import context
from sqlmodel import SQLModel
from app.core.db import sync_engine
from app.modules.auth import models as auth_models
from app.modules.catalog import models as catalog_models
from app.modules.leads import models as leads_models
from app.modules.users import models as users_models

target_metadata = SQLModel.metadata
with sync_engine().connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
