from test_flow import client, sign_in, draft

def test_native_defaults_and_shared_copy_are_versioned_and_new_draft_only(client):
    auth=sign_in(client)
    path='/api/admin/cms/defaults'
    initial=client.get(path,headers=auth).json()
    old=draft(client,auth,name='Before defaults')
    payload={'version':initial['version'],'static_sections':['payments'],'shared_copy':{'rooms.title':'Explore rooms'}}
    result=client.patch(path,headers=auth,json=payload)
    assert result.status_code==200,result.text
    try:
        assert result.json()['version']==initial['version']+1
        assert client.patch(path,headers=auth,json=payload).status_code==409
        new=draft(client,auth,name='After defaults')
        assert new['static_sections']==['payments']
        assert new['content_overrides']=={'rooms.title':'Explore rooms'}
        persisted=next(p for p in client.get('/api/admin/properties',headers=auth).json() if p['id']==old['id'])
        assert persisted['static_sections']==old['static_sections']
        assert persisted['content_overrides']==old['content_overrides']
        invalid={**payload,'version':result.json()['version'],'shared_copy':{'about.detail_1':'Property-specific fact'}}
        assert client.patch(path,headers=auth,json=invalid).status_code==422
        assert client.get(path).status_code==401
    finally:
        assert client.patch(path,headers=auth,json={**initial,'version':result.json()['version']}).status_code==200
