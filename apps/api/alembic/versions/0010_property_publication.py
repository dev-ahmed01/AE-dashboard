"""Snapshot approved property content and room inventory."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
from app import Property,capture_property_snapshot

revision='0010_property_publication'
down_revision='0009_custom_canvas'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    columns={c['name'] for c in sa.inspect(bind).get_columns('properties')}
    for col in (sa.Column('published_snapshot',sa.JSON(),nullable=True),sa.Column('published_version',sa.Integer(),nullable=True)):
        if col.name not in columns:op.add_column('properties',col)
    # The runtime model includes later additive programme fields. Ensure they
    # exist when upgrading a pre-publication database through this revision.
    for name in ('payment_policies','ambassadors','section_order'):
        if name not in columns:op.add_column('properties',sa.Column(name,sa.JSON(),nullable=False,server_default=sa.text("'[]'")))
    with Session(bind=bind,join_transaction_mode='rollback_only') as db:
        for p in db.scalars(sa.select(Property).where(Property.published.is_(True),Property.archived.is_(False))).all():
            if p.published_snapshot is None:
                p.published_snapshot=capture_property_snapshot(p)
                p.published_version=p.edit_version
        db.flush()

def downgrade():
    raise RuntimeError('Restore a verified backup before reverting publication snapshots.')
