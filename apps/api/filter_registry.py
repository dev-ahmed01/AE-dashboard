"""Canonical filter contract. Definitions are code-owned, never manually tagged per property."""
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Filter:
    key: str
    label: str
    scope: str
    source: str
    state: str
    reason: str = ''

FILTERS = (
    Filter('query','Search','property','name, city, address, postcode, university','ready'),
    Filter('city','City','property','city','ready'),
    Filter('university','University','property','university; university-category landmarks','normalize','Canonical university identity required'),
    Filter('budget','Budget','tenancy','rooms.price, currency, price_period; tenancies.weekly','normalize','Require an eligible rate and matching room/tenancy'),
    Filter('moveIn','Move-in month','tenancy','rooms.tenancies.start; rooms.available_from','normalize','Strict dates and confirmed availability required'),
    Filter('payment','Instalments','tenancy','property.facts.instalments; payment_policies','gap','Free text is not an exact set of offered payment plans'),
    Filter('guarantor','Guarantor','tenancy','payment_policies','gap','Explicit guarantor eligibility per applicable booking plan required'),
    Filter('type','Room type','room','rooms.room_type','normalize','Canonical room category'),
    Filter('bills','Bills included','property','property.facts.bills','ready','Unknown must remain unknown'),
    Filter('locality','Locality','property','address, postcode','gap','Canonical locality ID; do not infer from substring'),
    Filter('commute','Commute','location','landmarks.distance, landmarks.detail','gap','Require destination ID, transport mode and measured minutes'),
    Filter('amenity','Amenities','property','amenities; property.facts.other_common, other_special, car_parking, laundry_monthly','normalize','Map exact known synonyms, do not guess'),
    Filter('duration','Tenancy duration','tenancy','rooms.tenancies.weeks','normalize','Require valid matching tenancy'),
    Filter('roomSize','Room size','room','rooms.size_sqm','ready'),
    Filter('flatSize','Flatmates','room','rooms.facts.cluster_size','normalize','Define cluster size versus number of other occupants'),
    Filter('occupancy','Occupancy','room','rooms.facts.occupancy, max_occupancy, dual_occupancy','normalize','Couple eligibility requires explicit dual occupancy'),
    Filter('sharing','Sharing preferences','room','rooms.facts','gap','Explicit permitted sharing preference, never infer'),
    Filter('studentTypes','Student eligibility','tenancy','property.facts.non_students; policies','gap','Explicit student eligibility categories required'),
    Filter('accessibility','Accessibility','room','rooms.facts.accessible, accessibility_features','normalize','Only explicit accessible features qualify'),
    Filter('houseRules','House rules','property','property.facts.pets, non_students; policies','normalize','Other rules need explicit structured values'),
    Filter('sort','Sort','property','eligible matching rate; review_score, review_source_url; analytics','normalize','Popularity requires real analytics, not invented score'),
)

BY_KEY = {f.key: f for f in FILTERS}

def filter_registry():
    return [asdict(f) for f in FILTERS]
