"""Single source of truth for advertised room and starting prices."""
from datetime import date,timedelta
from decimal import Decimal

def _get(room,key,default=None):
    return room.get(key,default) if isinstance(room,dict) else getattr(room,key,default)

def effective_room_rate(room,illustrative=False):
    if not _get(room,'active',True) or _get(room,'availability')=='unavailable':return None
    if illustrative and any(t.get('illustrative') for t in (_get(room,'tenancies') or [])):
        return _get(room,'price')
    if _get(room,'availability')!='available':return None
    checked=_get(room,'rate_checked_at')
    if checked:
        try:
            if date.fromisoformat(str(checked))<date.today()-timedelta(days=30):return None
        except ValueError:return None
    return _get(room,'price')

def starting_rate(rooms,illustrative=False):
    eligible=[(effective_room_rate(r,illustrative),_get(r,'currency','GBP'),_get(r,'price_period','week')) for r in rooms]
    eligible=[(a,c,p) for a,c,p in eligible if a is not None]
    groups={(c,p) for _,c,p in eligible}
    if len(groups)!=1:
        return None,'GBP','week','Rates vary by currency or period' if len(groups)>1 else 'Ask about current rates'
    a,c,p=min(eligible,key=lambda v:Decimal(str(v[0])))
    return float(a),c,p,''

def contract_total(tenancy,currency,period):
    weekly=tenancy.get('weekly')
    weeks=tenancy.get('weeks')
    if weekly is None or not weeks or period!='week':return None
    return Decimal(str(weekly))*weeks
