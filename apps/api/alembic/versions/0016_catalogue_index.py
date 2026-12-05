"""Create and backfill approved catalogue search projection."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session, selectinload
from app import Property, CATALOGUE_INDEX_TABLES
from catalogue_index import sync

revision='0016_catalogue_index'
down_revision='0015_native_layout'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    for table in CATALOGUE_INDEX_TABLES:
        table.create(bind=bind,checkfirst=True)
    with Session(bind=bind,join_transaction_mode='rollback_only') as db:
        rows=db.scalars(sa.select(Property).where(Property.published.is_(True),Property.archived.is_(False))
            .options(selectinload(Property.rooms))).all()
        for p in rows:
            sync(db,p)
        db.flush()

def downgrade():
    for table in reversed(CATALOGUE_INDEX_TABLES):
        table.drop(bind=op.get_bind(),checkfirst=True)
