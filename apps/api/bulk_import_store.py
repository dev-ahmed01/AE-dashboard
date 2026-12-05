"""Import receipts and persistent provider identifiers; no external service."""
import sqlalchemy as sa

def install(metadata):
    global batch, identity, inventory_batch
    batch=sa.Table('listing_import_batches',metadata,
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('digest',sa.String(64),nullable=False,unique=True),
        sa.Column('provider_id',sa.String(80),nullable=False,index=True),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('created_by',sa.Integer,nullable=False),
        sa.Column('count',sa.Integer,nullable=False),
        sa.Column('status',sa.String(20),nullable=False,server_default='created'),
        sa.Column('receipt',sa.JSON,nullable=False))
    identity=sa.Table('listing_import_identities',metadata,
        sa.Column('provider_id',sa.String(80),primary_key=True),
        sa.Column('external_id',sa.String(80),primary_key=True),
        sa.Column('property_id',sa.Integer,sa.ForeignKey('properties.id',ondelete='SET NULL'),nullable=True,index=True),
        sa.Column('batch_id',sa.String(36),sa.ForeignKey('listing_import_batches.id'),nullable=False,index=True),
        sa.Column('identity_key',sa.String(64),nullable=False,unique=True))
    inventory_batch=sa.Table('listing_inventory_updates',metadata,
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('digest',sa.String(64),nullable=False,unique=True),
        sa.Column('provider_id',sa.String(80),nullable=False,index=True),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('created_by',sa.Integer,nullable=False),
        sa.Column('property_count',sa.Integer,nullable=False),
        sa.Column('room_count',sa.Integer,nullable=False),
        sa.Column('receipt',sa.JSON,nullable=False))
    return batch,identity,inventory_batch
