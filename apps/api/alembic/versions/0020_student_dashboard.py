"""Persist student-owned profile and tenancy requests."""
from alembic import op
from app import StudentProfile, StudentTenancy, StudentInternship

revision='0020_student_dashboard'
down_revision='0019_inventory_updates'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    StudentProfile.__table__.create(bind=bind,checkfirst=True)
    StudentTenancy.__table__.create(bind=bind,checkfirst=True)
    StudentInternship.__table__.create(bind=bind,checkfirst=True)

def downgrade():
    raise RuntimeError('Preserve student submissions; restore a verified backup.')
