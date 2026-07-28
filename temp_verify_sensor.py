from custom_components.plum_ecovent.sensor import PlumEcoventSensor

class DummyDefinition:
    address = 1
    name = 'Test sensor'
    key = 'test_sensor'
    device_class = None
    unit_of_measurement = None
    accuracy_decimals = None
    entity_category = None
    icon = None

class DummyEntry:
    entry_id = 'entry-123'
    title = 'Test'

entity = PlumEcoventSensor(None, None, DummyEntry(), DummyDefinition(), 0, device_info={})
print(type(entity).__name__, entity._attr_available)
