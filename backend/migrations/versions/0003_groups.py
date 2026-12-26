from alembic import op
from app.groups import Base

revision = "0003"
down_revision = "0002"
TABLES = ["groups", "group_items"]

def upgrade():
    op.get_bind()
    Base.metadata.create_all(op.get_bind(), tables=[Base.metadata.tables[t] for t in TABLES])

def downgrade():
    for t in reversed(TABLES):
        op.drop_table(t)
