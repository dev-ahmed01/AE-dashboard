"""Retire legacy template library without deleting any dependent pages."""
from alembic import op
import sqlalchemy as sa
revision='0016_template_reset'
down_revision='0015_native_layout'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('content_templates',sa.Column('retired',sa.Boolean(),nullable=False,server_default=sa.false()))
    # Remove unused test/imported templates. Keep dependencies of all existing
    # editorial pages, including drafts and archived pages, as retired records.
    op.execute(sa.text('DELETE FROM content_templates WHERE NOT EXISTS (SELECT 1 FROM editorial_pages WHERE editorial_pages.template_id = content_templates.id)'))
    op.execute(sa.text('UPDATE content_templates SET retired = TRUE'))

def downgrade():
    raise RuntimeError('Restore the verified pre-reset database backup.')
