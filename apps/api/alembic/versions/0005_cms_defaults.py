"""Add versioned native CMS defaults.

Revision ID: 0005_cms_defaults
Revises: 0006_right_panel
"""
from alembic import op
import sqlalchemy as sa

revision = '0005_cms_defaults'
down_revision = '0006_right_panel'
branch_labels = None
depends_on = None

def upgrade():
    # The baseline imports current metadata on a fresh install.
    if sa.inspect(op.get_bind()).has_table('cms_defaults'):
        return
    op.create_table('cms_defaults',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('version',sa.Integer(),nullable=False),
        sa.Column('static_sections',sa.JSON(),nullable=False),
        sa.Column('shared_copy',sa.JSON(),nullable=False))

def downgrade():
    raise RuntimeError('Restore a verified backup before reverting CMS defaults.')
