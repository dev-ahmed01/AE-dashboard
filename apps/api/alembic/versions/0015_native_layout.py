"""Persist native listing template section order and visibility."""
from alembic import op
import sqlalchemy as sa
revision='0015_native_layout'
down_revision='0014_editorial_modules'
branch_labels=None
depends_on=None
def upgrade():
    bind=op.get_bind()
    for table in ('properties','cms_defaults'):
        if 'section_order' not in {c['name'] for c in sa.inspect(bind).get_columns(table)}:
            op.add_column(table,sa.Column('section_order',sa.JSON(),nullable=False,server_default=sa.text("'[]'")))
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting native layout.')
