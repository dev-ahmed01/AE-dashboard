"""Persist safe native visual-layer styles."""
from alembic import op
import sqlalchemy as sa
revision='0008_visual_styles'
down_revision='0007_editorial_publication'
branch_labels=None
depends_on=None

def upgrade():
    if 'visual_styles' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns('properties')}:
        op.add_column('properties',sa.Column('visual_styles',sa.JSON(),nullable=False,server_default=sa.text("'{}'")))

def downgrade():
    raise RuntimeError('Restore a verified backup before reverting visual styles.')
