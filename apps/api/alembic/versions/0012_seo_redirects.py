"""Internal SEO redirect rules."""
from alembic import op
import sqlalchemy as sa
revision='0012_seo_redirects'
down_revision='0011_shared_bindings'
branch_labels=None
depends_on=None
def upgrade():
    if not sa.inspect(op.get_bind()).has_table('seo_redirects'):
        op.create_table('seo_redirects',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('source',sa.String(280),nullable=False,unique=True),sa.Column('destination',sa.String(280),nullable=False),sa.Column('status_code',sa.Integer(),nullable=False),sa.Column('active',sa.Boolean(),nullable=False),sa.Column('version',sa.Integer(),nullable=False))
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting SEO redirects.')
