from test_flow import client,sign_in,published,editor

def test_redirects_and_seo_directory(client):
    auth=sign_in(client)
    p,_=published(client,auth)
    path='/property/'+p['slug']
    url='/api/admin/seo/redirects'
    data={'source':'/property/old-kingston','destination':path,'status_code':301}
    assert client.post(url,json=data).status_code==401
    assert client.post(url,headers=editor(client,auth),json=data).status_code==403
    assert client.post(url,headers=auth,json={**data,'source':'/admin'}).status_code==422
    assert client.post(url,headers=auth,json={**data,'destination':'https://external.example'}).status_code==422
    assert client.post(url,headers=auth,json={**data,'source':path,'destination':'/listings'}).status_code==409
    created=client.post(url,headers=auth,json=data)
    assert created.status_code==201,created.text
    rule=created.json()
    result=client.get(data['source'],follow_redirects=False)
    assert result.status_code==301 and result.headers['location']==path
    assert client.post(url,headers=auth,json=data).status_code==409
    assert client.post(url,headers=auth,json={'source':'/site/another','destination':data['source']}).status_code==422
    status=client.get('/api/admin/seo/status',headers=auth).json()
    row=next(r for r in status['pages'] if r['id']==p['id'] and r['kind']=='property')
    assert row['in_sitemap'] and row['live']
    assert client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**p,'seo_title':'Draft only SEO title','noindex':True}).status_code==200
    row=next(r for r in client.get('/api/admin/seo/status',headers=auth).json()['pages'] if r['id']==p['id'] and r['kind']=='property')
    assert row['draft']['title']=='Draft only SEO title' and row['live']['title']!='Draft only SEO title' and row['in_sitemap']
    assert client.post('/api/admin/properties/'+str(p['id'])+'/archive',headers=auth).status_code==200
    assert client.get(data['source'],follow_redirects=False).status_code==404
    assert client.patch(url+'/'+str(rule['id']),headers=auth,json={**rule,'active':False}).status_code==200
    assert client.delete(url+'/'+str(rule['id']),headers=auth).status_code==200
