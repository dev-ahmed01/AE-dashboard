from datetime import datetime,timezone
from test_flow import client,sign_in,draft,room,getprop
import app as api

def test_one_time_reset_only_removes_existing_test_drafts(client):
    auth=sign_in(client)
    a=draft(client,auth,name='page 1',slug='page-1')
    b=draft(client,auth,name='page 2',slug='page-2')
    room(client,auth,a)
    keep=draft(client,auth,name='Keep me',slug='keep-me')
    with api.SessionLocal() as db:
        for ident in (a['id'],b['id']):
            db.get(api.Property,ident).updated_at=datetime(2026,11,28,tzinfo=timezone.utc)
        db.commit()
    api._reset_old_listing_drafts()
    assert [p['id'] for p in client.get('/api/admin/properties',headers=auth).json()]==[keep['id']]
    with api.SessionLocal() as db:
        assert db.scalar(api.select(api.Audit.reference).where(api.Audit.event==api._RESET_EVENT))=='removed=2;skipped=0'
    replacement=draft(client,auth,name='page 1',slug='page-1')
    api._reset_old_listing_drafts()
    assert getprop(client,auth,replacement['id'])
