import json
from datetime import date, timedelta
from test_flow import client, sign_in, draft, room, getprop
from catalogue_search import SearchInput, duration_band
import pytest

def call(client, **filters):
    res=client.post('/api/listing-search',json=filters)
    assert res.status_code==200,res.text
    return res.json()

def publish(client,auth,p):
    response=client.post(f"/api/admin/properties/{p['id']}/publish",headers=auth)
    assert response.status_code==200,response.text
    return response.json()

def plan(month,rate,weeks=51,**overrides):
    start=date(date.today().year+1,month,1)
    return {'weeks':weeks,'start':start.isoformat(),'end':(start+timedelta(weeks=weeks)).isoformat(),
            'weekly':rate,'availability':'Available','illustrative':False,**overrides}

def test_combined_room_tenancy_filters_and_matching_price(client):
    a=sign_in(client)
    p=draft(client,a,amenities=['Cycle storage','On-site gym'],
            content_overrides={'property.facts':json.dumps({'bills':'All included','pets':'Yes'})})
    room(client,a,p,room_type='En suite',price=200,tenancies=[plan(9,200)],
         size_sqm=14)
    p=getprop(client,a,p['id'])
    studio=room(client,a,p,room_type='Studio',price=250,size_sqm=24,
                tenancies=[plan(1,250,44),plan(9,350,51)],
                profile={'max_occupancy':'1','accessibility_features':'["Wheelchair accessible"]'})
    publish(client,a,p)
    assert call(client,room_type='Studio',budget=300,move_in_month=9)['total']==0
    assert call(client,room_type='Studio',budget=300,duration='45_52')['total']==0
    assert call(client,room_type='En suite',min_room_size=20)['total']==0
    assert call(client,room_type='En suite',accessibility=['Wheelchair accessible'])['total']==0
    result=call(client,room_type='Studio',move_in_month=9,amenities=['Gym','Bike storage'],
                bills='all',pets=True,min_room_size=20,occupancy='individual')
    assert result['total']==1
    assert result['items'][0]['from_price']==350
    assert result['items'][0]['matching_room_ids']==[studio['id']]
    assert result['facets']['room_type']=={'studio':1}
    assert result['facets']['move_in_month']=={'9':1}
    assert result['facets']['amenities']['gym']==1

def test_rates_availability_and_currency_are_not_inferred(client):
    a=sign_in(client)
    p=draft(client,a)
    room(client,a,p,room_type='Studio',price=100,rate_checked_at=(date.today()-timedelta(days=31)).isoformat(),
         tenancies=[plan(9,100)])
    p=getprop(client,a,p['id'])
    room(client,a,p,room_type='Shared',currency='EUR',price=200)
    p=getprop(client,a,p['id'])
    room(client,a,p,room_type='Apartment',price=90,tenancies=[plan(9,90,availability='Confirm availability')])
    p=getprop(client,a,p['id'])
    publish(client,a,p)
    assert call(client,budget=300)['total']==0
    result=call(client,budget=300,currency='EUR',room_type='Non en suite')
    assert result['items'][0]['from_price']==200
    assert call(client,room_type='Flat')['total']==0
    assert call(client,amenities=['Gym'])['total']==0
    assert call(client,bills='none')['total']==0
    assert call(client,pets=False)['total']==0
    assert call(client)['items'][0]['from_price'] is None

def test_publication_isolation_withdrawal_and_archive(client):
    a=sign_in(client)
    p=draft(client,a,amenities=['Gym'])
    r=room(client,a,p,price=315)
    p=publish(client,a,p)
    draft(client,a,name='Unpublished secret',city='London')
    assert call(client,q='Unpublished')['total']==0
    path=f"/api/admin/properties/{p['id']}"
    updated=client.patch(path,headers=a,json={**p,'city':'London','amenities':['Cinema room']})
    assert updated.status_code==200,updated.text
    assert call(client,city='London')['total']==0
    assert call(client,amenities=['Cinema room'])['total']==0
    assert call(client,amenities=['Gym'])['total']==1
    change=client.patch('/api/admin/rooms/'+str(r['id']),headers=a,
          json={**r,'active':False,'parent_edit_version':updated.json()['edit_version']})
    assert change.status_code==200,change.text
    assert call(client,budget=500)['total']==0
    assert client.post(path+'/archive',headers=a).status_code==200
    assert call(client)['total']==0

def test_distinct_property_facets_pagination_and_validation(client):
    a=sign_in(client)
    for name,price in [('Alpha residence',200),('Beta residence',300),('Gamma residence',100)]:
        p=draft(client,a,name=name,amenities=['Gym','On-site gym'])
        room(client,a,p,price=price)
        p=getprop(client,a,p['id'])
        room(client,a,p,price=price+20)
        publish(client,a,p)
    first=call(client,sort='low',page_size=2)
    assert first['total']==3 and first['total_pages']==2
    assert [p['name'] for p in first['items']]==['Gamma residence','Alpha residence']
    assert first['facets']['amenities']['gym']==3
    assert first['facets']['room_type']['en_suite']==3
    second=call(client,sort='low',page_size=2,page=2)
    assert [p['name'] for p in second['items']]==['Beta residence']
    assert second['facets']==first['facets']
    assert call(client,q='Nonexistent')['total']==0
    for invalid in ({'guarantor':'UK'},{'sort':'popular'},{'amenities':['unknown']},{'budget':-1},{'page_size':101}):
        assert client.post('/api/listing-search',json=invalid).status_code==422

def test_duration_bands_never_classify_long_stays_as_52_weeks():
    assert [duration_band(n) for n in (11,12,25,26,39,40,44,45,52,53)]==[
        'under_12','12_25','12_25','26_39','26_39','40_44','40_44','45_52','45_52','over_52']


def test_fixture_scale_distinct_counts_and_bounded_page():
    # Exercises the pure reference engine, not a PostgreSQL performance benchmark.
    from catalogue_search import search
    from decimal import Decimal
    candidate={'room_id':1,'room_type':'studio','size':Decimal(24),'flat_residents':None,
               'occupancy':{'individual'},'features':set(),'currency':'GBP','period':'week',
               'rate':Decimal(250),'start':date(date.today().year+1,9,1),'duration':'45_52'}
    records=[dict(id=i,name=f'Residence {i:04}',slug=f'residence-{i}',city='Kingston',
                  country='United Kingdom',address='Example street',postcode='',
                  universities={'kingston university':'Kingston University'},amenities={'gym'},
                  bills='all',pets=None,rating=None,gallery=[],candidates=[candidate]*10)
             for i in range(1,1001)]
    result=search(records,SearchInput(room_type='Studio',budget=300,move_in_month=9,page=42,page_size=24))
    assert result['total']==1000
    assert result['total_pages']==42
    assert len(result['items'])==16
    assert result['items'][0]['id']==985
    assert result['facets']['room_type']=={'studio':1000}
    assert result['facets']['amenities']=={'gym':1000}
