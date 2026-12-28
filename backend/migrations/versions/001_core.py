from alembic import op
from schema_v1 import Base

revision = "001"
down_revision = None


def upgrade():
    Base.metadata.create_all(op.get_bind(), checkfirst=False)


def downgrade():
    Base.metadata.drop_all(op.get_bind())

