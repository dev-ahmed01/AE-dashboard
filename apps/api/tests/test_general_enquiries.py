"""General (non-listing) enquiries from the public marketing site."""
import os
import pytest
from fastapi.testclient import TestClient

os.environ.update({
 'DATABASE_URL':'sqlite:///:memory:',
 'JWT_SECRET':'test-secret-with-32-plus-characters-for-ci-only',
 'ADMIN_EMAIL':'admin@example.com',
 'ADMIN_PASSWORD':'not-a-real-admin-password',
 'APP_ENVIRONMENT':'testing',
 'DEV_AUTO_VERIFY_EMAIL':'1',
})
import app as api

PAYLOAD={'name':'Marketing Lead','email':'Lead@Example.com','phone':'+44 7700 900000',
         'subject':'Partnership','message':'I would like to list my property.',
         'source':'https://skillsalazar.com/','consent':True}


@pytest.fixture
def client():
    api.Base.metadata.drop_all(api.engine)
    with TestClient(api.app) as c:
        yield c


def sign_in(client,email='admin@example.com',password='not-a-real-admin-password'):
    r=client.post('/api/auth/login',json={'email':email,'password':password})
    assert r.status_code==200,r.text
    return {'Authorization':'Bearer '+r.json()['token']}


def test_consent_is_required(client):
    assert client.post('/api/general-enquiries',json={**PAYLOAD,'consent':False}).status_code==422


def test_stored_and_visible_in_admin(client):
    r=client.post('/api/general-enquiries',json=PAYLOAD)
    assert r.status_code==201,r.text
    assert r.json()['status']=='new'
    rows=client.get('/api/admin/general-enquiries',headers=sign_in(client)).json()
    assert len(rows)==1
    row=rows[0]
    assert row['email']=='lead@example.com'        # normalised to lowercase
    assert row['source']=='https://skillsalazar.com/'  # attribution preserved
    assert row['subject']=='Partnership'


def test_admin_list_requires_staff(client):
    assert client.get('/api/admin/general-enquiries').status_code in (401,403)


def test_rapid_duplicate_is_collapsed(client):
    a=client.post('/api/general-enquiries',json=PAYLOAD)
    b=client.post('/api/general-enquiries',json=PAYLOAD)
    assert a.status_code==201 and b.status_code==201
    assert a.json()['id']==b.json()['id']
    assert len(client.get('/api/admin/general-enquiries',headers=sign_in(client)).json())==1


def test_status_can_be_advanced(client):
    created=client.post('/api/general-enquiries',json=PAYLOAD).json()
    r=client.patch('/api/admin/general-enquiries/'+str(created['id']),headers=sign_in(client),json={'status':'contacted'})
    assert r.status_code==200,r.text
    assert r.json()['status']=='contacted'
