from test_flow import client,sign_in,published,getprop

def test_shared_links_update_drafts_not_live(client):
    auth=sign_in(client)
    url='/api/admin/cms/defaults'
    initial=client.get(url,headers=auth).json()
    p,_=published(client,auth)
    cfg=client.patch(url,headers=auth,json={**initial,'shared_copy':{'rooms.title':'Choose your room'}}).json()
    link='/api/admin/cms/shared-usage/'+str(p['id'])
    linked=client.patch(link,headers=auth,json={'edit_version':p['edit_version'],'defaults_version':cfg['version'],'keys':['rooms.title']})
    assert linked.status_code==200,linked.text
    try:
        assert getprop(client,auth,p['id'])['content_overrides']['rooms.title']=='Choose your room'
        assert client.get('/api/properties/'+p['slug']).json()['content_overrides'].get('rooms.title')!='Choose your room'
        next_cfg=client.patch(url,headers=auth,json={**cfg,'shared_copy':{'rooms.title':'Find your room'}})
        assert next_cfg.status_code==200,next_cfg.text
        cfg=next_cfg.json()
        current=getprop(client,auth,p['id'])
        assert current['content_overrides']['rooms.title']=='Find your room'
        assert current['has_unpublished_changes']
        assert client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**current,'content_overrides':{'rooms.title':'Local change'}}).status_code==409
        assert client.post('/api/admin/properties/'+str(p['id'])+'/publish',headers=auth).status_code==200
        assert client.get('/api/properties/'+p['slug']).json()['content_overrides']['rooms.title']=='Find your room'
    finally:
        current=getprop(client,auth,p['id'])
        assert client.patch(link,headers=auth,json={'edit_version':current['edit_version'],'defaults_version':cfg['version'],'keys':[]}).status_code==200
        assert client.patch(url,headers=auth,json={**initial,'version':cfg['version']}).status_code==200
