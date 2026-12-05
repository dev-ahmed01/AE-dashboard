"""Reference implementation of approved-inventory faceted search.

All predicates on a room/tenancy must hold on the same candidate. No manual
property tags, demo fixtures, draft values or guessed eligibility are used.
This module deliberately has no database writes and can be reused by an indexed
projection later without changing the public search contract.
"""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from catalogue_vocabulary import key, room_type, amenity_id, normalize_amenities
from property_facts import facts, room_facts

ROOM_AMENITIES = {'private_bathrooms', 'step_free', 'wheelchair_accessible', 'adapted_bathroom'}
ACCESSIBILITY = ROOM_AMENITIES - {'private_bathrooms'}
UNIVERSITY_CATEGORIES = {'universities & education', 'universities & colleges'}
DURATIONS = ('under_12', '12_25', '26_39', '40_44', '45_52', 'over_52')

class SearchInput(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    q: str = Field(default='', max_length=200)
    property_ids: list[int] | None = Field(default=None, max_length=500)
    city: str = Field(default='', max_length=120)
    university: str = Field(default='', max_length=200)
    room_type: str | None = None
    budget: Decimal | None = Field(default=None, ge=0, le=1000000)
    currency: str = Field(default='GBP', pattern=r'^[A-Z]{3}$')
    period: Literal['week','month'] = 'week'
    bills: Literal['all','some','none'] | None = None
    amenities: list[str] = Field(default_factory=list, max_length=50)
    move_in_month: int | None = Field(default=None, ge=1, le=12)
    move_in_year: int | None = Field(default=None, ge=2020, le=2100)
    duration: Literal['under_12','12_25','26_39','40_44','45_52','over_52'] | None = None
    min_room_size: Decimal | None = Field(default=None, ge=0, le=10000)
    max_flat_residents: int | None = Field(default=None, ge=1, le=100)
    occupancy: Literal['individual','couples','group'] | None = None
    instalments: int | None = Field(default=None,ge=1,le=6)
    guarantor: Literal['no_uk_required','international_accepted','uk_required'] | None = None
    student_type: Literal['undergraduate','postgraduate','mature','exchange'] | None = None
    sharing: Literal['female_only','male_only','mixed'] | None = None
    locality: str = Field(default='',max_length=240)
    guests: bool | None = None
    commute_destination: str = Field(default='',max_length=340)
    commute_mode: Literal['walk','cycle','transit'] | None = None
    commute_max_minutes: int | None = Field(default=None,ge=1,le=600)
    accessibility: list[str] = Field(default_factory=list, max_length=10)
    pets: bool | None = None
    sort: Literal['default','low','high','rated'] = 'default'
    page: int = Field(default=1, ge=1, le=100000)
    page_size: int = Field(default=24, ge=1, le=100)

    @model_validator(mode='after')
    def complete_commute(self):
        if any((self.commute_destination,self.commute_mode,self.commute_max_minutes)) and not all((self.commute_destination.strip(),self.commute_mode,self.commute_max_minutes)):
            raise ValueError('Commute requires destination, mode and maximum minutes')
        return self

    @field_validator('room_type')
    @classmethod
    def normalize_room(cls, value):
        if value is None:
            return None
        normalized = room_type(value)
        if not normalized:
            raise ValueError('Unknown room type')
        return normalized

    @field_validator('amenities','accessibility')
    @classmethod
    def normalize_options(cls, values, info):
        result = set()
        for value in values:
            normalized = amenity_id(value)
            if not normalized or (info.field_name == 'accessibility' and normalized not in ACCESSIBILITY):
                raise ValueError('Unknown '+info.field_name+' option: '+value)
            result.add(normalized)
        return sorted(result)

def _list(value):
    if isinstance(value, list):
        return value
    try:
        data = json.loads(value or '[]')
        return data if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []

def _date(value):
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    try:
        result = date.fromisoformat(value)
        return result if result.isoformat() == value else None
    except ValueError:
        return None

def _amount(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = Decimal(str(value))
        return result if result.is_finite() and result >= 0 else None
    except (InvalidOperation, ValueError):
        return None

def _positive_int(value):
    amount = _amount(value)
    return int(amount) if amount is not None and amount > 0 and amount == int(amount) else None

def duration_band(weeks):
    if weeks is None:
        return None
    return DURATIONS[0 if weeks < 12 else 1 if weeks <= 25 else 2 if weeks <= 39 else 3 if weeks <= 44 else 4 if weeks <= 52 else 5]

def _candidates(room, profile, today, index_mode=False):
    if not room.active or room.availability != 'available':
        return []
    checked = _date(room.rate_checked_at)
    fresh = checked is not None and today-timedelta(days=30) <= checked <= today
    base_rate = _amount(room.price) if fresh or index_mode else None
    room_features = set(normalize_amenities(_list(profile.get('accessibility_features')))['ids']) & ACCESSIBILITY
    if key(room.bathroom) == 'private' or profile.get('bathroom_arrangement') in ('Private ensuite','Private separate bathroom'):
        room_features.add('private_bathrooms')
    occupancy = set()
    if _positive_int(profile.get('max_occupancy')) == 1:
        occupancy.add('individual')
    if profile.get('dual_occupancy') == 'Yes':
        occupancy.add('couples')
    common = dict(room_id=room.id, room_type=room_type(room.room_type), size=_amount(room.size_sqm),
                  flat_residents=_positive_int(profile.get('cluster_size')), occupancy=occupancy,
                  features=room_features, currency=room.currency, period=room.price_period, checked=checked)
    plans = room.tenancies or []
    if not plans:
        start = _date(room.available_from)
        return [dict(common, tenancy_index=None, start=start if start and (index_mode or start >= today) else None,
                     end=None, duration=None, rate=base_rate, instalments=None, guarantor=None, student_type=None, sharing=None, group=False)]
    result = []
    for i, plan in enumerate(plans):
        if not isinstance(plan, dict) or plan.get('illustrative') or key(plan.get('availability')) != 'available':
            continue
        start, end = _date(plan.get('start')), _date(plan.get('end'))
        if (plan.get('start') and start is None) or (plan.get('end') and end is None):
            continue
        if (not index_mode and ((start and start < today) or (end and end <= today))) or (start and end and end <= start):
            continue
        weeks = _positive_int(plan.get('weeks'))
        if start and end and weeks and (end-start).days != weeks*7:
            # Contradictory dates must not qualify for date/duration filters.
            continue
        amount = plan.get('weekly' if room.price_period == 'week' else 'monthly')
        rate = (base_rate if amount is None else _amount(amount)) if fresh or index_mode else None
        # Each booking option is an independent combination, never a cross-product
        # of instalments/guarantor/sharing across different payment options.
        for option in plan.get('booking_options') or [{}]:
            for student in option.get('student_types') or [None]:
                result.append(dict(common, tenancy_index=i, start=start, end=end,
                    duration=duration_band(weeks), rate=rate, instalments=option.get('instalments'),
                    guarantor=option.get('guarantor') or None, student_type=student,
                    sharing=option.get('sharing') or None, group=option.get('group_booking') is True))
    return result

def project(p, today=None, index_mode=False):
    """Input is an approved published_property snapshot, not a mutable ORM draft."""
    today = today or date.today()
    f = facts(p.content_overrides)
    amenities = set(normalize_amenities([*(p.amenities or []), *_list(f['other_common']), *_list(f['other_special'])])['ids'])
    # Financial fields describe costs, not a guarantee of an amenity unless explicit.
    if f['car_parking'] in ('Paid','Included'):
        amenities.add('parking')
    if f['laundry_monthly'] is not None:
        amenities.add('laundry')
    # Property-wide claims cannot stand in for a qualifying individual room.
    amenities -= ROOM_AMENITIES
    universities = {}
    if p.university and p.university.strip():
        universities[key(p.university)] = p.university.strip()
    for item in p.landmarks or []:
        if isinstance(item, dict) and key(item.get('category')) in UNIVERSITY_CATEGORIES:
            label = item.get('name')
            if key(label):
                universities.setdefault(key(label), label.strip())
    commutes=[]
    for item in p.landmarks or []:
        if not isinstance(item,dict) or not key(item.get('name')):continue
        mode=item.get('commute_mode')
        minutes=_positive_int(item.get('commute_minutes'))
        checked=_date(item.get('commute_checked_at'))
        source=item.get('commute_source_url') or ''
        if mode not in ('walk','cycle','transit') or not minutes or minutes>600 or not checked or not source.startswith('https://'):continue
        if not index_mode and not today-timedelta(days=180)<=checked<=today:continue
        commutes.append(dict(destination=p.city+' · '+item['name'].strip(),mode=mode,minutes=minutes,checked=checked,source=source))
    candidates = []
    for r in p.rooms:
        candidates.extend(_candidates(r, room_facts(p.content_overrides,r.id), today, index_mode=index_mode))
    rating = _amount(p.review_score) if p.review_source_url else None
    if rating is not None and rating > 5:
        rating = None
    return dict(id=p.id, name=p.name, slug=p.slug, city=p.city, country=p.country,
                address=p.address, postcode=p.postcode, universities=universities,
                amenities=amenities, bills={'All included':'all','Some included':'some','Not included':'none'}.get(f['bills']),
                pets={'Yes':True,'No':False}.get(f['pets']), guests={'Yes':True,'No':False}.get(f['guests']),
                locality=(p.city+' · '+f['locality'].strip()) if f['locality'].strip() else None, rating=rating,
                gallery=(p.gallery or [])[:8], candidates=candidates,commutes=commutes)

def _room_match(c, s):
    if s.room_type and c['room_type'] != s.room_type:
        return False
    if s.min_room_size is not None and (c['size'] is None or c['size'] < s.min_room_size):
        return False
    if s.max_flat_residents is not None and (c['flat_residents'] is None or c['flat_residents'] > s.max_flat_residents):
        return False
    if s.occupancy == 'group' and not c.get('group'):
        return False
    if s.occupancy in ('individual','couples') and s.occupancy not in c['occupancy']:
        return False
    for field in ('instalments','guarantor','student_type','sharing'):
        value=getattr(s,field)
        if value is not None and c.get(field)!=value:return False
    if not (set(s.accessibility) | (set(s.amenities) & ROOM_AMENITIES)) <= c['features']:
        return False
    start = c['start']
    if s.move_in_month is not None and (start is None or start.month != s.move_in_month):
        return False
    if s.move_in_year is not None and (start is None or start.year != s.move_in_year):
        return False
    if s.duration and c['duration'] != s.duration:
        return False
    if s.budget is not None and (c['rate'] is None or c['currency'] != s.currency or c['period'] != s.period or c['rate'] > s.budget):
        return False
    return True

def _room_requested(s):
    return any((s.room_type, s.min_room_size is not None, s.max_flat_residents is not None,
                s.occupancy, s.accessibility, set(s.amenities) & ROOM_AMENITIES,
                s.move_in_month, s.move_in_year, s.duration, s.budget is not None,
                s.instalments is not None,s.guarantor,s.student_type,s.sharing))

def search(projected, s):
    """Page distinct properties and count distinct current-result facets."""
    results = []
    counters = {k:Counter() for k in ('city','university','room_type','amenities','bills','move_in_month','duration','accessibility','occupancy','pets','instalments','guarantor','student_type','sharing','locality','guests','commute_destination')}
    for p in projected:
        if s.property_ids is not None and p['id'] not in s.property_ids:
            continue
        if s.city and key(p['city']) != key(s.city):
            continue
        if s.university and key(s.university) not in p['universities']:
            continue
        if s.q and key(s.q) not in key(' '.join(str(v or '') for v in (p['name'],p['city'],p['address'],p['postcode'],*p['universities'].values()))):
            continue
        if s.bills and p['bills'] != s.bills:
            continue
        if s.pets is not None and p['pets'] is not s.pets:
            continue
        if s.guests is not None and p.get('guests') is not s.guests:continue
        if s.locality and key(p.get('locality'))!=key(s.locality):continue
        if s.commute_destination and not any(key(v['destination'])==key(s.commute_destination) and v['mode']==s.commute_mode and v['minutes']<=s.commute_max_minutes for v in p.get('commutes',[])):continue
        if not (set(s.amenities)-ROOM_AMENITIES) <= p['amenities']:
            continue
        matched = [c for c in p['candidates'] if _room_match(c,s)]
        if _room_requested(s) and not matched:
            continue
        rates = [c['rate'] for c in matched if c['rate'] is not None and c['currency']==s.currency and c['period']==s.period]
        price = min(rates) if rates else None
        types = sorted({c['room_type'] for c in matched if c['room_type']})
        results.append(dict(id=p['id'],name=p['name'],slug=p['slug'],city=p['city'],country=p['country'],
                            address=p['address'],postcode=p['postcode'],universities=sorted(p['universities'].values()),
                            gallery=p['gallery'], room_types=types,bills=p['bills'],
                            from_price=float(price) if price is not None else None,currency=s.currency,price_period=s.period,
                            rating=float(p['rating']) if p['rating'] is not None else None,
                            matching_room_ids=sorted({c['room_id'] for c in matched})))
        room_features = {f for c in matched for f in c['features']}
        for k, values in dict(city={p['city']} if p['city'] else set(),university=set(p['universities'].values()),
            room_type=set(types),amenities=p['amenities']|room_features,
            bills={p['bills']} if p['bills'] else set(),
            move_in_month={str(c['start'].month) for c in matched if c['start']},
            duration={c['duration'] for c in matched if c['duration']},
            accessibility=room_features & ACCESSIBILITY,occupancy={v for c in matched for v in c['occupancy']} | ({'group'} if any(c.get('group') for c in matched) else set()),
            instalments={str(c['instalments']) for c in matched if c.get('instalments') is not None},
            guarantor={c['guarantor'] for c in matched if c.get('guarantor')},student_type={c['student_type'] for c in matched if c.get('student_type')},
            sharing={c['sharing'] for c in matched if c.get('sharing')},locality={p['locality']} if p.get('locality') else set(),
            guests={str(p['guests']).lower()} if p.get('guests') is not None else set(),
            commute_destination={v['destination'] for v in p.get('commutes',[])},
            pets={str(p['pets']).lower()} if p['pets'] is not None else set()).items():
            counters[k].update(values)
    results.sort(key=lambda r:(key(r['name']),r['id']))
    if s.sort in ('low','high'):
        results.sort(key=lambda r:(r['from_price'] is None, (r['from_price'] or 0)*(1 if s.sort=='low' else -1)))
    elif s.sort == 'rated':
        results.sort(key=lambda r:(r['rating'] is None,-(r['rating'] or 0)))
    total = len(results)
    offset = (s.page-1)*s.page_size
    return dict(items=results[offset:offset+s.page_size],total=total,page=s.page,page_size=s.page_size,
                total_pages=(total+s.page_size-1)//s.page_size,
                facets={k:dict(sorted(v.items())) for k,v in counters.items()},
                facet_semantics='current_matching_properties')
