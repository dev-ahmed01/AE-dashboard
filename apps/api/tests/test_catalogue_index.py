"""SQL/reference parity and publication projection checks."""
from datetime import date, timedelta
import json
import os
from decimal import Decimal
from types import SimpleNamespace
import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session
from test_flow import client, sign_in, draft, room, getprop
import app as api
import catalogue_index as idx
from catalogue_search import SearchInput, project, search

def test_sql_reference_parity_and_republication(client):
    a=sign_in(client)
    p=draft(client,a,amenities=['Gym','Cycle storage'],university='Kingston University',
        content_overrides={'property.facts':json.dumps({'bills':'All included','pets':'Yes'})})
    start=date(date.today().year+1,9,1)
    plan={'weeks':51,'start':start.isoformat(),'end':(start+timedelta(weeks=51)).isoformat(),
          'weekly':350,'availability':'Available','illustrative':False}
    room(client,a,p,room_type='Studio',price=250,size_sqm=24,tenancies=[plan],
         profile={'max_occupancy':'1','accessibility_features':'["Wheelchair accessible"]'})
    p=getprop(client,a,p['id'])
    room(client,a,p,room_type='Shared',price=200,size_sqm=12)
    res=client.post(f"/api/admin/properties/{p['id']}/publish",headers=a)
    assert res.status_code==200,res.text
    for params in ({},{'room_type':'Studio','move_in_month':9},{'room_type':'Shared','budget':200},
        {'amenities':['Gym','Bike storage'],'bills':'all','pets':True},{'accessibility':['Wheelchair accessible']},
        {'room_type':'Studio','budget':300},{'university':'Kingston University'},{'sort':'high'},
        {'q':'%'}):
        s=SearchInput(**params)
        with api.SessionLocal() as db:
            expected=search((project(x) for x in api._catalogue_rows(db)),s)
            assert idx.search_sql(db,s)==expected,params
    current=getprop(client,a,p['id'])
    changed=client.patch(f"/api/admin/properties/{p['id']}",headers=a,
        json={**current,'city':'Birmingham','amenities':['Cinema room']})
    assert changed.status_code==200,changed.text
    assert client.post('/api/listing-search',json={'city':'Birmingham'}).json()['total']==0
    pub=client.post(f"/api/admin/properties/{p['id']}/publish",headers=a)
    assert pub.status_code==200,pub.text
    assert client.post('/api/listing-search',json={'city':'Birmingham','amenities':['Cinema room']}).json()['total']==1
    assert client.post('/api/listing-search',json={'amenities':['Gym']}).json()['total']==0

def test_query_time_freshness_and_room_restore(client):
    a=sign_in(client);p=draft(client,a)
    r=room(client,a,p,price=200)
    pub=client.post(f"/api/admin/properties/{p['id']}/publish",headers=a)
    assert pub.status_code==200,pub.text
    with api.SessionLocal() as db:
        assert idx.search_sql(db,SearchInput(budget=300),today=date.today())['total']==1
        assert idx.search_sql(db,SearchInput(budget=300),today=date.today()+timedelta(days=31))['total']==0
    current=getprop(client,a,p['id'])
    removed=client.patch('/api/admin/rooms/'+str(r['id']),headers=a,
        json={**r,'active':False,'parent_edit_version':current['edit_version']})
    assert removed.status_code==200,removed.text
    assert client.post('/api/listing-search',json={'budget':300}).json()['total']==0
    current=getprop(client,a,p['id'])
    restored=client.patch('/api/admin/rooms/'+str(r['id']),headers=a,
        json={**current['rooms'][0],'active':True,'price':999,'parent_edit_version':current['edit_version']})
    assert restored.status_code==200,restored.text
    result=client.post('/api/listing-search',json={'budget':300}).json()
    assert result['total']==1 and result['items'][0]['from_price']==200

@pytest.mark.skipif(not os.getenv('CATALOGUE_TEST_DATABASE_URL'),reason='Requires dedicated PostgreSQL CI database')
def test_postgres_indexed_inventory_scale():
    """Real PostgreSQL, 1000 properties / 10000 candidate plans, no timing assertion."""
    engine=sa.create_engine(os.environ['CATALOGUE_TEST_DATABASE_URL'])
    assert engine.dialect.name=='postgresql'
    # CI provides a disposable isolated database; do not drop or reset a shared database.
    api.Base.metadata.create_all(engine)
    today=date.today()
    start=date(today.year+1,9,1)
    try:
        with Session(engine) as db:
            properties=[];rooms=[];projections=[];candidates=[];facets=[]
            for i in range(1,1001):
                properties.append(dict(id=i,name=f'Residence {i:04}',slug=f'residence-{i}',city='Kingston',
                    published=True,published_version=1,archived=False))
                rooms.append(dict(id=i,property_id=i,name='Studio',room_type='Studio',availability='available',
                    price=Decimal(250),currency='GBP',price_period='week',rate_checked_at=today,active=True))
                projections.append(dict(property_id=i,version=1,name=f'Residence {i:04}',name_key=f'residence {i:04}',
                    slug=f'residence-{i}',city='Kingston',city_key='kingston',country='United Kingdom',
                    address='',postcode='',search_text='kingston',bills='all',gallery=[]))
                facets.append(dict(property_id=i,kind='amenities',value='gym',label='gym'))
                for j in range(10):
                    candidates.append(dict(property_id=i,room_id=i,tenancy_index=j,room_type='studio',size=24,
                        flat_residents=None,individual=True,couples=False,currency='GBP',period='week',
                        rate=250,checked=today,start=start,end=start+timedelta(weeks=51),duration='45_52',
                        **{f:False for f in idx.FEATURES}))
            for table,records in ((api.Property.__table__,properties),(api.Room.__table__,rooms),
                (idx.prop,projections),(idx.candidate,candidates),(idx.facet,facets)):
                db.execute(sa.insert(table),records)
            result=idx.search_sql(db,SearchInput(room_type='Studio',budget=300,move_in_month=9,
                amenities=['Gym'],page=42,page_size=24))
            assert result['total']==1000 and result['total_pages']==42
            assert len(result['items'])==16 and result['items'][0]['id']==985
            assert result['facets']['amenities']=={'gym':1000}
            assert result['facets']['room_type']=={'studio':1000}
            db.rollback()
    finally:
        engine.dispose()
