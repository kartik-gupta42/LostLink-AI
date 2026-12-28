from alembic import context
from db import engine
from access import AccessBase
from schema_v1 import Base
from organizations_schema import OrgBase

if context.config.cmd_opts and (
    getattr(context.config.cmd_opts, "autogenerate", False)
    or getattr(context.config.cmd_opts, "cmd", [None])[0].__name__ == "check"
):
    import models

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=[Base.metadata, AccessBase.metadata, OrgBase.metadata],
    )
    with context.begin_transaction():
        context.run_migrations()
