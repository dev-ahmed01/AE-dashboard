"""Independent payment policies and optional ambassador programme cards."""
from alembic import op
import sqlalchemy as sa
revision='0013_property_programmes'
down_revision='0012_seo_redirects'
branch_labels=None
depends_on=None
def upgrade():
    bind=op.get_bind()
    columns={c['name'] for c in sa.inspect(bind).get_columns('properties')}
    for name in ('payment_policies','ambassadors'):
        if name not in columns:
            op.add_column('properties',sa.Column(name,sa.JSON(),nullable=False,server_default=sa.text("'[]'")))
    # Preserve existing policy text in place. New payment fields are opt-in,
    # not an automatic reclassification of contractual terms.
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting property programme fields.')
