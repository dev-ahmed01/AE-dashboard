"""Persist section-local custom canvas layers."""
from alembic import op
import sqlalchemy as sa
revision='0009_custom_canvas'
down_revision='0008_visual_styles'
branch_labels=None
depends_on=None
def upgrade():
    if 'custom_layers' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns('properties')}:
        op.add_column('properties',sa.Column('custom_layers',sa.JSON(),nullable=False,server_default=sa.text("'[]'")))
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting custom canvas layers.')
