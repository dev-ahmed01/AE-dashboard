from test_flow import client, sign_in

def test_publication_is_frozen_until_republished_and_archive_restores_draft(client):
    auth=sign_in(client)
    template=client.post('/api/admin/templates',headers=auth,data={'name':'Snapshot guide'},files={'file':('snapshot.html',b'<main><section><h1>Original headline</h1><p>Original body</p></section></main>','text/html')}).json()
    tid=template['id']
    assert client.patch(f'/api/admin/templates/{tid}',headers=auth,json={'fields':template['fields'],'approved':True}).status_code==200
    created=client.post('/api/admin/pages',headers=auth,json={'title':'Snapshot editorial test','template_id':tid,'seo_title':'Snapshot guide','meta_description':'A complete accommodation guide for students looking for a residence near campus.'})
    assert created.status_code==201,created.text
    page=created.json()
    path=f"/api/admin/pages/{page['id']}"
    public='/site/'+page['slug']
    assert client.get(public).status_code==404
    first=client.post(path+'/publish',headers=auth).json()
    assert first['published_version']==first['edit_version']
    before=client.get(public).text
    assert 'Original headline' in before
    changed=client.patch(path,headers=auth,json={**first,'values':{template['fields'][0]['key']:'Revised headline'},'noindex':True})
    assert changed.status_code==200,changed.text
    assert changed.json()['has_unpublished_changes'] is True
    assert client.get(public).text==before
    assert 'Revised headline' in client.get(path+'/preview',headers=auth).text
    assert client.post(path+'/publish',headers=auth).status_code==200
    assert 'Revised headline' in client.get(public).text
    assert client.get(public).headers['x-robots-tag']=='noindex, nofollow'
    assert client.post(path+'/archive',headers=auth).status_code==200
    assert client.get(public).status_code==404
    assert client.post(path+'/publish',headers=auth).status_code==409
    restored=client.post(path+'/restore',headers=auth).json()
    assert not restored['archived'] and not restored['published']
    assert client.get(public).status_code==404
