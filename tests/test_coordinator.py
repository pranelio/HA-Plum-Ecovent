import os
import sys

import pytest

# make repo root available
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from custom_components.plum_ecovent.coordinator import PlumEcoventCoordinator
from custom_components.plum_ecovent.sensor import PlumEcoventSensor


def test_sensor_entities_are_lightweight_to_initialize() -> None:
    class DummyDefinition:
        address = 1
        name = "Test sensor"
        key = "test_sensor"
        device_class = None
        unit_of_measurement = None
        accuracy_decimals = None
        entity_category = None
        icon = None

    class DummyEntry:
        entry_id = "entry-123"
        title = "Test"

    entity = PlumEcoventSensor(None, None, DummyEntry(), DummyDefinition(), 0, device_info={})

    assert entity is not None
    assert entity._attr_available is True


def test_minor_partial_failure_threshold_is_not_warning() -> None:
    assert PlumEcoventCoordinator._should_warn_partial_failure(1, 40) is False


def test_partial_failure_threshold_warns_by_ratio() -> None:
    assert PlumEcoventCoordinator._should_warn_partial_failure(2, 5) is True


def test_partial_failure_threshold_warns_by_count() -> None:
    assert PlumEcoventCoordinator._should_warn_partial_failure(3, 40) is True


@pytest.mark.asyncio
async def test_coordinator_returns_previous_data_when_modbus_reads_fail() -> None:
    class DummyManager:
        async def read_holding_registers(self, address, count):
            return None

    class DummyDefinition:
        address = 1
        key = "test_sensor"
        name = "Test sensor"

    coordinator = type(
        "DummyCoordinator",
        (),
        {"_key": staticmethod(PlumEcoventCoordinator._key)},
    )()
    coordinator.data = {"DummyDefinition:1:test_sensor": 42}
    coordinator._cycle = 0
    coordinator._logged_partial_failure = False
    coordinator._logged_total_failure = False
    coordinator._defs = [DummyDefinition()]
    coordinator._manager = DummyManager()

    result = await PlumEcoventCoordinator._async_update_data(coordinator)

    assert result["DummyDefinition:1:test_sensor"] == 42
