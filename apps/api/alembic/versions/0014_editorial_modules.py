"""Classify editorial pages as category or solution without changing public URLs."""
from alembic import op
import sqlalchemy as sa
revision='0014_editorial_modules'
down_revision='0013_property_programmes'
branch_labels=None
depends_on=None
def upgrade():
    if 'page_module' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns('editorial_pages')}:
        op.add_column('editorial_pages',sa.Column('page_module',sa.String(20),nullable=False,server_default='category'))
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting editorial modules.')
