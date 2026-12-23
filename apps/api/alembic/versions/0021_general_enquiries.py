"""Persist general (non-listing) enquiries from the public marketing site."""
from alembic import op
from app import GeneralEnquiry

revision='0021_general_enquiries'
down_revision='0020_student_dashboard'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    GeneralEnquiry.__table__.create(bind=bind,checkfirst=True)

def downgrade():
    raise RuntimeError('Preserve submitted enquiries; restore a verified backup.')
