"""Explicit shared field links for property drafts."""
from alembic import op
import sqlalchemy as sa
revision='0011_shared_bindings'
down_revision='0010_property_publication'
branch_labels=None
depends_on=None
def upgrade():
    if not sa.inspect(op.get_bind()).has_table('shared_bindings'):
        op.create_table('shared_bindings',sa.Column('property_id',sa.Integer(),sa.ForeignKey('properties.id',ondelete='CASCADE'),primary_key=True),sa.Column('keys',sa.JSON(),nullable=False))
def downgrade():
    raise RuntimeError('Restore a verified backup before reverting shared bindings.')
