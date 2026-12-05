from datetime import date,timedelta
import json
from test_flow import client,sign_in,draft,room,getprop
from test_catalogue_search import call,publish,plan
from catalogue_search import SearchInput,project,search
import app as api
import catalogue_index as idx
from bs4 import BeautifulSoup

def test_booking_combinations_commute_and_locality(client):
    a=sign_in(client)
    p=draft(client,a,content_overrides={'property.facts':json.dumps({'locality':'Town Centre','guests':'Yes'})},
        landmarks=[{'name':'University Campus','category':'Universities & colleges','detail':'5 min walk',
            'commute_mode':'walk','commute_minutes':12,'commute_checked_at':date.today().isoformat(),
            'commute_source_url':'https://example.com/route'},
            {'name':'Other Campus','detail':'5 min walk'},
            {'name':'Old Campus','commute_mode':'walk','commute_minutes':5,
            'commute_checked_at':(date.today()-timedelta(days=181)).isoformat(),
            'commute_source_url':'https://example.com/old'}])
    options=[{'instalments':1,'guarantor':'no_uk_required','student_types':['undergraduate','postgraduate'],
              'sharing':'mixed','group_booking':True},
             {'instalments':4,'guarantor':'uk_required','student_types':['postgraduate'],'sharing':'female_only'}]
    room(client,a,p,room_type='Studio',price=250,tenancies=[plan(9,250,booking_options=options)])
    p=getprop(client,a,p['id'])
    room(client,a,p,room_type='En suite',price=150)
    publish(client,a,p)
    for params,expected in [
        ({'instalments':4,'guarantor':'no_uk_required'},0),
        ({'instalments':4,'guarantor':'uk_required','student_type':'undergraduate'},0),
        ({'instalments':4,'sharing':'mixed'},0),
        ({'instalments':1,'occupancy':'group','student_type':'postgraduate'},1),
        ({'instalments':4,'occupancy':'group'},0),
        ({'instalments':4,'guarantor':'uk_required','sharing':'female_only','student_type':'postgraduate'},1),
        ({'instalments':4,'budget':200},0),
        ({'locality':'Kingston upon Thames · Town Centre','guests':True},1),
        ({'locality':'Town Centre'},0),({'guests':False},0),
        ({'commute_destination':'Kingston upon Thames · University Campus','commute_mode':'walk','commute_max_minutes':15},1),
        ({'commute_destination':'Kingston upon Thames · University Campus','commute_mode':'walk','commute_max_minutes':10},0),
        ({'commute_destination':'Kingston upon Thames · University Campus','commute_mode':'cycle','commute_max_minutes':15},0),
        ({'commute_destination':'Kingston upon Thames · Old Campus','commute_mode':'walk','commute_max_minutes':15},0),
        ({'commute_destination':'Kingston upon Thames · Other Campus','commute_mode':'walk','commute_max_minutes':15},0),
    ]:
        result=call(client,**params)
        assert result['total']==expected,params
        with api.SessionLocal() as db:
            assert idx.search_sql(db,SearchInput(**params))==search((project(x) for x in api._catalogue_rows(db)),SearchInput(**params)),params
    result=call(client,instalments=4)
    assert result['items'][0]['from_price']==250
    assert result['facets']['instalments']=={'4':1}
    assert result['facets']['guarantor']=={'uk_required':1}
    assert result['facets']['student_type']=={'postgraduate':1}
    assert client.post('/api/listing-search',json={'commute_max_minutes':15}).status_code==422
    readiness=client.get(f"/api/admin/properties/{p['id']}/filter-readiness",headers=a).json()
    assert all(next(f for f in readiness['filters'] if f['key']==k)['status']=='available' for k in ('payment','guarantor','commute','locality','sharing','studentTypes','houseRules'))
    soup=BeautifulSoup(client.get('/listings').text,'html.parser')
    for field in ('searchInstalments','searchGuarantor','searchStudentType','searchSharing','searchLocality','searchCommuteDestination','searchGuests'):
        assert soup.select_one('#'+field)
    assert len(soup.select('#searchCommuteDestination option'))==2
