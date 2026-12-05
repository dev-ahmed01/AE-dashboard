"""Staff-only diagnostic of saved property data; never changes inventory."""
from catalogue_search import project
from catalogue_vocabulary import normalize_amenities
from filter_registry import FILTERS

def readiness(p):
    data=project(p)
    cs=data['candidates']
    known={
        'query':bool(p.name),'city':bool(p.city and p.city.strip()),
        'university':bool(data['universities']),
        'budget':any(c['rate'] is not None for c in cs),
        'moveIn':any(c['start'] is not None for c in cs),
        'type':any(c['room_type'] for c in cs),
        'bills':data['bills'] is not None,
        'amenity':bool(data['amenities'] or any(c['features'] for c in cs)),
        'duration':any(c['duration'] for c in cs),
        'roomSize':any(c['size'] is not None for c in cs),
        'flatSize':any(c['flat_residents'] is not None for c in cs),
        'occupancy':any(c['occupancy'] or c.get('group') for c in cs),
        'payment':any(c.get('instalments') is not None for c in cs),
        'guarantor':any(c.get('guarantor') for c in cs),
        'studentTypes':any(c.get('student_type') for c in cs),
        'sharing':any(c.get('sharing') for c in cs),
        'locality':bool(data['locality']),
        'commute':bool(data['commutes']),
        'accessibility':any(c['features'] & {'step_free','wheelchair_accessible','adapted_bathroom'} for c in cs),
        'houseRules':data['pets'] is not None or data['guests'] is not None,
        'sort':bool(any(c['rate'] is not None for c in cs) or data['rating'] is not None),
    }
    rows=[]
    for f in FILTERS:
        status='needs_structured_field' if f.state=='gap' else 'available' if known.get(f.key,False) else 'not_confirmed'
        rows.append(dict(key=f.key,label=f.label,scope=f.scope,source=f.source,status=status,
                         note=f.reason if f.state=='gap' else 'At least one confirmed value exists' if status=='available' else 'No qualifying saved value'))
    return dict(property_id=p.id,edit_version=p.edit_version,eligible_candidates=len(cs),
                filters=rows,available=sum(r['status']=='available' for r in rows),
                unmapped_amenities=normalize_amenities(p.amenities or [])['unmapped'],
                publication='published' if p.published and p.published_version==p.edit_version else 'draft')
