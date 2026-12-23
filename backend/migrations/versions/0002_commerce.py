from alembic import op
from app.models import Base

revision = "0002"
down_revision = "0001"
TABLES = ["users", "tokens", "cart_items", "orders"]

def upgrade():
    Base.metadata.create_all(op.get_bind(), tables=[Base.metadata.tables[t] for t in TABLES])

def downgrade():
    for t in reversed(TABLES):
        op.drop_table(t)
