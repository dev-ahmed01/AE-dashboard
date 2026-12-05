"""Create derived onboarding receipts and provider identities."""
from alembic import op
from app import BULK_IMPORT_TABLES
revision='0018_bulk_onboarding'
down_revision='0017_booking_filters'
branch_labels=None
depends_on=None
def upgrade():
    for table in BULK_IMPORT_TABLES:table.create(bind=op.get_bind(),checkfirst=True)
def downgrade():
    raise RuntimeError('Preserve import receipts and provider identities; restore a verified backup.')
