"""Extend derived catalogue index with confirmed booking combinations."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session, selectinload
from app import Property
from catalogue_index import sync, route

revision='0017_booking_filters'
down_revision='0016_catalogue_index'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    definitions={
        'catalogue_property_index':[sa.Column('guests',sa.Boolean),sa.Column('locality',sa.String(240)),sa.Column('locality_key',sa.String(240))],
        'catalogue_candidate_index':[sa.Column('group_booking',sa.Boolean,nullable=False,server_default=sa.false()),
            sa.Column('instalments',sa.Integer),sa.Column('guarantor',sa.String(40)),
            sa.Column('student_type',sa.String(30)),sa.Column('sharing',sa.String(30))]}
    for table,columns in definitions.items():
        existing={c['name'] for c in sa.inspect(bind).get_columns(table)}
        for col in columns:
            if col.name not in existing:op.add_column(table,col)
    for table,name,column in [('catalogue_property_index','ix_catalogue_property_index_locality_key','locality_key'),
                              ('catalogue_candidate_index','ix_catalogue_candidate_index_instalments','instalments')]:
        if name not in {i['name'] for i in sa.inspect(bind).get_indexes(table)}:op.create_index(name,table,[column])
    route.create(bind=bind,checkfirst=True)
    with Session(bind=bind,join_transaction_mode='rollback_only') as db:
        for p in db.scalars(sa.select(Property).where(Property.published.is_(True),Property.archived.is_(False)).options(selectinload(Property.rooms))):
            sync(db,p)
        db.flush()

def downgrade():
    route.drop(bind=op.get_bind(),checkfirst=True)
    # Derived data only; no approved property facts are destroyed.
    for table,name in [('catalogue_property_index','ix_catalogue_property_index_locality_key'),('catalogue_candidate_index','ix_catalogue_candidate_index_instalments')]:
        op.drop_index(name,table_name=table)
    for table,cols in [('catalogue_property_index',('guests','locality','locality_key')),('catalogue_candidate_index',('group_booking','instalments','guarantor','student_type','sharing'))]:
        for col in cols:op.drop_column(table,col)
