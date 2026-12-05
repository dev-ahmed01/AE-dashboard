from filter_registry import FILTERS, BY_KEY, filter_registry

def test_filter_registry_covers_approved_archive_controls():
    expected = {'query','city','university','budget','moveIn','payment','guarantor',
                'type','bills','locality','commute','amenity','duration','roomSize',
                'flatSize','occupancy','sharing','studentTypes','accessibility','houseRules','sort'}
    assert set(BY_KEY) == expected
    assert len(FILTERS) == len(BY_KEY)
    assert all(f.source and f.scope in {'property','room','tenancy','location'} for f in FILTERS)
    assert all(f.reason for f in FILTERS if f.state != 'ready')
    assert all(f.state in {'ready','normalize','gap'} for f in FILTERS)

def test_registry_maps_explicit_structured_booking_data():
    for key in ('payment','guarantor','locality','commute','sharing','studentTypes'):
        assert BY_KEY[key].state in ('ready','normalize')
    for key in ('budget','moveIn','duration'):
        assert BY_KEY[key].scope == 'tenancy'
    assert BY_KEY['roomSize'].scope == 'room'
    assert BY_KEY['amenity'].scope == 'property'
    assert len(filter_registry()) == len(FILTERS)
