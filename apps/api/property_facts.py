"""Validated structured property facts stored in existing versioned CMS JSON."""
import json
import re
from pydantic import BaseModel, Field, ConfigDict, field_validator, TypeAdapter
from typing import Literal

class AdditionalBill(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str = Field(max_length=120)
    amount: float | None = Field(default=None,ge=0,le=100000000,allow_inf_nan=False)

class PropertyFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    currency: Literal['','GBP','EUR','USD','INR','AUD','CAD','NZD','AED','SGD'] = ''
    distance_unit: Literal['','mile','km'] = ''
    car_parking: Literal['','Not Available','Paid','Included'] = ''
    outdoor_games: str = Field(default='',max_length=2000)
    indoor_games: str = Field(default='',max_length=2000)
    other_special: str = Field(default='',max_length=12000)
    additional_bills: str = Field(default='',max_length=20000)
    other_common: str = Field(default='',max_length=12000)
    laundry_details: str = Field(default='',max_length=240)
    laundry_monthly: int | None = Field(default=None,ge=0,le=999)
    bill_wifi: float | None = Field(default=None,ge=0,le=100000000)
    bill_electricity: float | None = Field(default=None,ge=0,le=100000000)
    bill_heating: float | None = Field(default=None,ge=0,le=100000000)
    bill_water: float | None = Field(default=None,ge=0,le=100000000)
    bill_insurance: float | None = Field(default=None,ge=0,le=100000000)
    additional_fees: str = Field(default='',max_length=240)
    year: int | None = Field(default=None,ge=1600,le=2100)
    highest_floor: int | None = Field(default=None,ge=0,le=999)
    total_rooms: int | None = Field(default=None,ge=0,le=100000)
    entrances: str = Field(default='',max_length=240)
    non_students: Literal['','Yes','No'] = ''
    pets: Literal['','Yes','No'] = ''
    accom_cashback: float | None = Field(default=None,ge=0,le=100000)
    property_cashback: float | None = Field(default=None,ge=0,le=100000)
    group_discount: float | None = Field(default=None,ge=0,le=100000)
    internship_amount: float | None = Field(default=None,ge=0,le=100000)
    offer_order: str = ''
    offers_as_repeater: Literal['','Yes'] = ''

    @field_validator('additional_bills')
    @classmethod
    def valid_additional_bills(cls, value):
        if value:
            rows=TypeAdapter(list[AdditionalBill]).validate_json(value)
            if len(rows)>100:raise ValueError('Maximum 100 additional bills')
        return value

    @field_validator('other_special','other_common')
    @classmethod
    def valid_other_special(cls, value):
        if value.strip().startswith('['):
            rows=TypeAdapter(list[str]).validate_json(value)
            if len(rows)>100 or any(len(row)>120 for row in rows):raise ValueError('Maximum 100 amenities, each up to 120 characters')
        return value

    @field_validator('offer_order')
    @classmethod
    def valid_offer_order(cls, value):
        if value:
            keys=value.split(',')
            if len(keys)!=4 or set(keys)!={'accom_cashback','property_cashback','group_discount','internship_amount'}:
                raise ValueError('Offer order must contain each standard offer exactly once')
        return value
    check_in: str = Field(default='',max_length=120)
    check_out: str = Field(default='',max_length=5)
    key_charge: str = Field(default='',max_length=120)
    lockout_charge: str = Field(default='',max_length=120)
    laundry_charge: str = Field(default='',max_length=120)
    insurance: Literal['','Included','Not included','Optional'] = ''
    bills: Literal['','All included','Some included','Not included'] = ''
    cctv: str = Field(default='',max_length=240)
    staff: str = Field(default='',max_length=240)
    deposit: str = Field(default='',max_length=240)
    instalments: str = Field(default='',max_length=240)
    payment_methods: str = Field(default='',max_length=240)
class RoomPhoto(BaseModel):
    model_config=ConfigDict(extra='forbid')
    url: str = Field(max_length=2048)
    alt: str = Field(default='',max_length=240)
    @field_validator('url')
    @classmethod
    def valid_url(cls,value):
        from page_content import IMAGE_URL
        if not IMAGE_URL.fullmatch(value):raise ValueError('Invalid room photo URL')
        return value

class BedroomEntry(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str = Field(default='',max_length=120)
    size: str = Field(default='',pattern=r'^(?:[0-9]{1,4}(?:\.[0-9]{0,2})?)?
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)


    max_size: str = Field(default='',pattern=r'^(?:[0-9]{1,4}(?:\.[0-9]{0,2})?)?
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump(exclude_defaults=True)
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    apartment_size: str = Field(default='',pattern=r'^(?:[0-9]{1,4}(?:\.[0-9]{0,2})?)?
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    max_occupancy: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    accessible: Literal['','Yes','No'] = ''
    booking_type: Literal['','Entire flat','Individual bedroom'] = ''
    in_room_washbasin: Literal['','Yes','No'] = ''
    bathroom_residents: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bathroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    toilet_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    shower_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    ensuite_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    shared_bath_count: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bathroom_cleaning: Literal['','Included','Resident managed','Chargeable'] = ''
    bathroom_cleaning_frequency: Literal['','Daily','Weekly','Fortnightly','Other'] = ''
    kitchen_residents: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    cooking_stations: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    kitchen_cleaning: Literal['','Included','Resident managed','Chargeable'] = ''
    kitchen_type: Literal['','Kitchenette','Full kitchen','Limited cooking facilities','No cooking facilities'] = ''
    kitchen_layout: Literal['','Open plan','Separate'] = ''
    hob_type: Literal['','Electric','Induction','Gas','None'] = ''
    hob_zones: str = Field(default='',pattern=r'^[0-9]{0,2}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    living_layout: Literal['','Integrated','Separate','Open plan'] = ''
    wifi_speed: str = Field(default='',pattern=r'^[0-9]{0,5}
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    study_features: str = Field(default='',max_length=12000)
    comfort_features: str = Field(default='',max_length=12000)
    accessibility_features: str = Field(default='',max_length=12000)
    bedrooms: str = Field(default='',max_length=35000)
    room_photos: str = Field(default='',max_length=50000)
    floor_plan: str = Field(default='',max_length=2048)
    virtual_tour: str = Field(default='',max_length=2048)
    room_video: str = Field(default='',max_length=2048)
    price_basis: Literal['','Per person','Per room','Entire flat'] = ''
    dual_surcharge: str = Field(default='',pattern=r'^(?:[0-9]{1,5}(?:\.[0-9]{0,2})?)?
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)

    @field_validator('bedrooms','room_photos')
    @classmethod
    def validate_room_records(cls,value,info):
        if value:
            rows=TypeAdapter(list[BedroomEntry] if info.field_name=='bedrooms' else list[RoomPhoto]).validate_json(value)
            if len(rows)>20:raise ValueError('Maximum 20 entries')
        return value

    @field_validator('floor_plan','virtual_tour','room_video')
    @classmethod
    def validate_media(cls,value,info):
        from page_content import IMAGE_URL
        if value and not (IMAGE_URL.fullmatch(value) if info.field_name=='floor_plan' else re.fullmatch(r'https://[^\s<>"\x27]+',value)):
            raise ValueError('Enter a valid media URL')
        return value

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features','study_features','comfort_features','accessibility_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    bed: str = Field(default='',max_length=80)
    bathroom: Literal['','Private ensuite','Private separate','Shared'] = ''
    facilities: list[str] = Field(default_factory=list,max_length=80)
    @field_validator('facilities')
    @classmethod
    def validate_facilities(cls,value):
        if any(not x.strip() or len(x)>120 for x in value):raise ValueError('Invalid bedroom facility')
        return value

class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
    occupancy: Literal['','Entire place','Private room','Shared room'] = ''
    bedroom_count: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    room_layout: str = Field(default='',max_length=120)
    room_grade: str = Field(default='',max_length=80)
    bathroom_arrangement: Literal['','Private ensuite','Shared ensuite','Private separate bathroom','Shared separate bathroom'] = ''
    living_access: Literal['','Private','Shared','Not available'] = ''
    cluster_size: str = Field(default='',pattern=r'^[0-9]{0,2}$')
    bedroom_features: str = Field(default='',max_length=12000)
    bathroom_features: str = Field(default='',max_length=12000)
    kitchen_facilities: str = Field(default='',max_length=12000)
    living_features: str = Field(default='',max_length=12000)

    @field_validator('bedroom_features','bathroom_features','kitchen_facilities','living_features')
    @classmethod
    def validate_room_facility_list(cls,value):
        if value:
            items=TypeAdapter(list[str]).validate_json(value)
            if len(items)>80 or any(not item.strip() or len(item)>120 for item in items):
                raise ValueError('Enter up to 80 non-empty facilities per group, each at most 120 characters')
        return value

    dual_occupancy: Literal['','Yes','No'] = ''
    deposit: float | None = Field(default=None,ge=0,le=100000)
    cashback: float | None = Field(default=None,ge=0,le=100000)

def facts(overrides):
    return PropertyFacts.model_validate_json((overrides or {}).get('property.facts','{}')).model_dump()
def room_facts(overrides,room_id):
    rows=json.loads((overrides or {}).get('rooms.facts','{}'))
    return RoomFacts.model_validate(rows.get(str(room_id),{})).model_dump()
def store_room_facts(overrides,room_id,profile):
    values=dict(overrides or {})
    rows=json.loads(values.get('rooms.facts','{}'))
    rows[str(room_id)]=profile.model_dump()
    values['rooms.facts']=json.dumps(rows,ensure_ascii=False)
    return values
def validate_facts(key,value):
    if not isinstance(value,str) or len(value)>200000:raise ValueError('Invalid structured facts')
    if key=='property.facts':
        model=PropertyFacts.model_validate_json(value)
        if model.total_rooms is not None and model.total_rooms>999:raise ValueError('total_rooms: enter at most three digits')
        for key in ('bill_wifi','bill_electricity','bill_heating','bill_water','bill_insurance'):
            amount=getattr(model,key)
            if amount is not None and amount>999:raise ValueError(key+': enter an amount from 0 to 999')
        for row in TypeAdapter(list[AdditionalBill]).validate_json(model.additional_bills or '[]'):
            if row.amount is not None and row.amount>999:raise ValueError('additional_bills: enter an amount from 0 to 999')
        for label, time in [('Check-in time',model.check_in),('Check-out time',model.check_out)]:
            if time and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time):
                raise ValueError(label+' must be a valid HH:MM time (24-hour format)')
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
CURRENCY_SYMBOLS={'GBP':'£','EUR':'€','USD':'$','INR':'₹','AUD':'A$','CAD':'C$','NZD':'NZ$','AED':'AED ','SGD':'S$'}
def gbp(value,currency='GBP'):
    return CURRENCY_SYMBOLS.get(currency,currency+' ')+format(value,'.2f').rstrip('0').rstrip('.')
def property_stats(f):
    return [label for label in [
        'Established '+str(f['year']) if f.get('year') else '',
        'Highest floor: '+str(f['highest_floor']) if f.get('highest_floor') is not None else '',
        str(f['total_rooms'])+' rooms' if f.get('total_rooms') is not None else '',
        'Entrances: '+f['entrances'] if f.get('entrances') else '',
        'Non-students allowed: '+f['non_students'] if f.get('non_students') else '',
        'Pets allowed: '+f['pets'] if f.get('pets') else '',
    ] if label]
def structured_offers(f):
    if f.get('offers_as_repeater')=='Yes':return []
    definitions={
        'accom_cashback':('Accom by Emlen cashback','gift'),
        'property_cashback':('Property cashback','wallet'),
        'group_discount':('Group discount','users'),
        'internship_amount':('Student internship opportunities','briefcase'),
    }
    order=f.get('offer_order','').split(',') if f.get('offer_order') else list(definitions)
    result=[]
    for key in order:
        amount=f.get(key)
        if amount is None or (amount==0 and not f.get('offer_order')):
            continue
        label,icon=definitions[key]
        highlighted=gbp(amount,f.get('currency') or 'GBP')+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Mode of payment'),('additional_fees','Additional fees')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
