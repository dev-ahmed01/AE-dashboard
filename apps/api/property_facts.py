"""Validated structured property facts stored in existing versioned CMS JSON."""
import json
import re
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Literal

class PropertyFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    year: int | None = Field(default=None,ge=1600,le=2100)
    highest_floor: int | None = Field(default=None,ge=0,le=300)
    total_rooms: int | None = Field(default=None,ge=0,le=100000)
    entrances: str = Field(default='',max_length=240)
    non_students: Literal['','Yes','No'] = ''
    pets: Literal['','Yes','No'] = ''
    accom_cashback: float | None = Field(default=None,ge=0,le=100000)
    property_cashback: float | None = Field(default=None,ge=0,le=100000)
    group_discount: float | None = Field(default=None,ge=0,le=100000)
    internship_amount: float | None = Field(default=None,ge=0,le=100000)
    offer_order: str = ''

    @field_validator('offer_order')
    @classmethod
    def valid_offer_order(cls, value):
        if value:
            keys=value.split(',')
            if len(keys)!=4 or set(keys)!={'accom_cashback','property_cashback','group_discount','internship_amount'}:
                raise ValueError('Offer order must contain each standard offer exactly once')
        return value
    check_in: str = Field(default='',max_length=120)
    check_out: str = Field(default='',max_length=5,pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$|^
    key_charge: str = Field(default='',max_length=120)
    lockout_charge: str = Field(default='',max_length=120)
    laundry_charge: str = Field(default='',max_length=120)
    insurance: Literal['','Included','Not included','Optional'] = ''
    bills: Literal['','All included','Some included','Not included'] = ''
    cctv: Literal['','Yes','No'] = ''
    staff: str = Field(default='',max_length=240)
    deposit: str = Field(default='',max_length=240)
    instalments: str = Field(default='',max_length=240)
    payment_methods: str = Field(default='',max_length=240)
class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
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
def gbp(value):
    return '£'+format(value,'.2f').rstrip('0').rstrip('.')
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
        highlighted=gbp(amount)+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_in','Check-in time'),('check_out','Check-out time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Payment methods')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
)
    key_charge: str = Field(default='',max_length=120)
    lockout_charge: str = Field(default='',max_length=120)
    laundry_charge: str = Field(default='',max_length=120)
    insurance: Literal['','Included','Not included','Optional'] = ''
    bills: Literal['','All included','Some included','Not included'] = ''
    cctv: Literal['','Yes','No'] = ''
    staff: str = Field(default='',max_length=240)
    deposit: str = Field(default='',max_length=240)
    instalments: str = Field(default='',max_length=240)
    payment_methods: str = Field(default='',max_length=240)
class RoomFacts(BaseModel):
    model_config=ConfigDict(extra='forbid')
    floor: str = Field(default='',max_length=80)
    bed: str = Field(default='',max_length=80)
    desk: Literal['','Yes','No'] = ''
    kitchen_features: str = Field(default='',max_length=240)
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
    if key=='property.facts':PropertyFacts.model_validate_json(value)
    else:
        rows=json.loads(value)
        if not isinstance(rows,dict) or len(rows)>500:raise ValueError('Invalid room facts')
        for key,row in rows.items():
            if not key.isdigit():raise ValueError('Invalid room identifier')
            RoomFacts.model_validate(row)
def cashback(f):
    values=[f.get('accom_cashback'),f.get('property_cashback')]
    return None if all(v is None for v in values) else round(sum(v or 0 for v in values),2)
def gbp(value):
    return '£'+format(value,'.2f').rstrip('0').rstrip('.')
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
        highlighted=gbp(amount)+('/month' if key=='internship_amount' else '')
        result.append({'title':label,'description':label+' '+highlighted,'highlight':highlighted,'icon':icon})
    return result
def structured_policies(f,kind):
    entries= [('check_in','Check-in time'),('cctv','CCTV'),('staff','Guard / staff')] if kind=='rules' else [('key_charge','Replacement access key'),('lockout_charge','Lockout charge'),('laundry_charge','Laundry charge'),('insurance','Insurance'),('bills','Bills'),('deposit','Security deposit'),('instalments','Instalments'),('payment_methods','Payment methods')]
    return [{'question':label,'answer':f[key],'popup':''} for key,label in entries if f.get(key)]
