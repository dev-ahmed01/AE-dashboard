"""Create offline inventory update receipts."""
from alembic import op
from app import BULK_IMPORT_TABLES
revision='0019_inventory_updates'
down_revision='0018_bulk_onboarding'
branch_labels=None
depends_on=None

def upgrade():
    BULK_IMPORT_TABLES[-1].create(bind=op.get_bind(),checkfirst=True)

def downgrade():
    raise RuntimeError('Preserve inventory update receipts; restore a verified backup.')
