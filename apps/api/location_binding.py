"""Shared address formatting for property detail, map and archive renderers."""
import re
from urllib.parse import urlencode

def address_text(address='',city='',postcode='',country=''):
    result=[]
    seen=set()
    for value in (address,city,postcode,country):
        for part in str(value or '').split(','):
            part=re.sub(r'\s+',' ',part).strip()
            key=part.casefold()
            if not part or key in seen:continue
            # A postcode may already be embedded in a street/address field.
            if any(re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',existing) for existing in seen):continue
            seen.add(key);result.append(part)
    return ', '.join(result)

def property_address(p):
    return address_text(*(getattr(p,key,'') for key in ('address','city','postcode','country')))

def map_search(address):
    return 'https://www.google.com/maps/search/?'+urlencode({'api':1,'query':address})

def map_directions(address,destination):
    return 'https://www.google.com/maps/dir/?'+urlencode({'api':1,'origin':address,'destination':destination,'travelmode':'walking'})
