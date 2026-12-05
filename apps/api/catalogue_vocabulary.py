"""Deterministic vocabulary shared by catalogue projections and future bulk imports.

Only explicit, reviewed aliases are accepted. Unknown source labels are returned
for staff review; they never become a positive or negative public filter claim.
"""
import re
import unicodedata

def key(value):
    if not isinstance(value, str):
        return ''
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value).casefold().strip()
                  .replace('–', '-').replace('—', '-').replace('‑', '-'))

ROOM_ALIASES = {
    'en_suite': ('En suite','En-suite','Ensuite'),
    'non_en_suite': ('Non en suite','Non-en-suite','Non ensuite','Non-ensuite','Shared'),
    'studio': ('Studio','Studios'),
    'flat': ('Flat','Flats','Apartment','Apartments'),
}

# These are the current archive labels, plus explicit equivalent terms from
# the existing editor. Scope-sensitive accessibility and bathroom claims
# must still be matched against their original property or room record.
AMENITY_ALIASES = {
    'bike_storage': ('Bike storage','Cycle storage','Bicycle storage','Secure bike storage'),
    'breakfast': ('Breakfast',),
    'cctv': ('CCTV','Security cameras','CCTV surveillance'),
    'cinema': ('Cinema room','Cinema'),
    'coffee_bar': ('Coffee bar',),
    'common_kitchen': ('Common kitchen','Communal kitchen'),
    'communal_tv': ('Communal TV','TV lounge'),
    'concierge': ('Concierge','24/7 concierge'),
    'courier_handling': ('Courier handling',),
    'courtyard': ('Courtyard','Terrace courtyard'),
    'dance_studio': ('Dance studio',),
    'games_room': ('Games room',),
    'garden': ('Garden',),
    'kitchen_cleaning': ('Kitchen cleaning',),
    'meeting_rooms': ('Meeting room','Meeting rooms'),
    'gym': ('On-site gym','Gym','Fitness centre','Fitness center'),
    'laundry': ('On-site laundry','Laundry','Laundry facilities (paid)','Laundry room','Launderette'),
    'maintenance': ('On-site maintenance','Maintenance'),
    'outdoor_area': ('Outdoor area',),
    'private_bathrooms': ('Private bathrooms','Private bathroom'),
    'private_dining': ('Private dining',),
    'reception_parcels': ('Reception & parcels',),
    'roof_terrace': ('Roof terrace',),
    'secure_entry': ('Secure entry','Fob access'),
    'shared_kitchen': ('Shared kitchen',),
    'shuttle_bus': ('Shuttle bus',),
    'social_events': ('Social events','Resident events','Regular events'),
    'social_spaces': ('Social spaces','Common room','Common room / Lounge'),
    'step_free': ('Step-free access','Step free access'),
    'study_spaces': ('Study spaces','Study rooms','Study area'),
    'vending': ('Vending machine','Vending machines'),
    'wheelchair_accessible': ('Wheelchair accessible','Wheelchair-accessible'),
    'adapted_bathroom': ('Adapted bathroom',),
    'parking': ('Car parking','Parking'),
    'wifi': ('Wi-Fi','WiFi','Wi Fi','Wireless internet'),
}

def alias_index(groups):
    index = {}
    for canonical, labels in groups.items():
        for label in (canonical, *labels):
            normalized = key(label)
            if normalized in index and index[normalized] != canonical:
                raise ValueError('Conflicting alias: ' + label)
            index[normalized] = canonical
    return index

ROOM_INDEX = alias_index(ROOM_ALIASES)
AMENITY_INDEX = alias_index(AMENITY_ALIASES)

def room_type(value):
    return ROOM_INDEX.get(key(value))

def amenity_id(value):
    return AMENITY_INDEX.get(key(value))

def normalize_amenities(values):
    known, unknown = set(), []
    seen_unknown = set()
    for value in values or ():
        normalized = key(value)
        if not normalized:
            continue
        canonical = AMENITY_INDEX.get(normalized)
        if canonical:
            known.add(canonical)
        elif normalized not in seen_unknown:
            unknown.append(value.strip())
            seen_unknown.add(normalized)
    return {'ids': sorted(known), 'unmapped': unknown}
