from alembic import context
from db import engine
from access import AccessBase
from schema_v1 import Base

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=[Base.metadata, AccessBase.metadata])
    with context.begin_transaction():
        context.run_migrations()

