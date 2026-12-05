from catalogue_vocabulary import room_type, amenity_id, normalize_amenities, alias_index

def test_existing_editor_and_archive_room_types_share_ids():
    assert room_type('Shared') == room_type('Non en suite') == 'non_en_suite'
    assert room_type('Apartment') == room_type('Flat') == 'flat'
    assert room_type('En-suite') == room_type('Ensuite') == 'en_suite'
    assert room_type('Studio') == 'studio'
    assert room_type('Private room') is None

def test_amenity_aliases_and_unknowns():
    values = ['Gym','On-site gym','Cycle storage','Bike storage','Study area',
              'Study spaces','Vending machines','Vending machine','  New facility  ',
              'new facility','Fitness studio','High-speed internet','Pets not allowed']
    assert normalize_amenities(values) == {
        'ids': ['bike_storage','gym','study_spaces','vending'],
        'unmapped': ['New facility','Fitness studio','High-speed internet','Pets not allowed']}
    assert amenity_id('Not wheelchair accessible') is None
    assert amenity_id('Wheelchair-accessible') == 'wheelchair_accessible'
    assert amenity_id('Common kitchen') != amenity_id('Shared kitchen')

def test_unknown_values_are_not_boolean_claims():
    assert normalize_amenities([]) == {'ids': [], 'unmapped': []}
    assert amenity_id(None) is None
    assert room_type('') is None

def test_alias_collisions_fail_at_startup():
    import pytest
    with pytest.raises(ValueError):
        alias_index({'a': ('Same',), 'b': ('same',)})
