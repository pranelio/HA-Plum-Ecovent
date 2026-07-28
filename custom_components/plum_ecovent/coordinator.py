"""Coordinator to batch Modbus reads for Plum Ecovent."""
from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, Tuple
from datetime import timedelta

try:
    from homeassistant.helpers.update_coordinator import (  # type: ignore
        DataUpdateCoordinator,
        UpdateFailed,
    )
except Exception:  # Running outside Home Assistant for tests
    class UpdateFailed(Exception):
        pass

    class DataUpdateCoordinator:  # type: ignore
        def __init__(self, hass=None, logger=None, name=None, update_interval=None):
            self.hass = hass
            self.logger = logger
            self.name = name
            self.update_interval = update_interval
            self.data: Dict[str, Any] = {}
            self.last_update_success = True

        async def async_config_entry_first_refresh(self):
            self.data = await self._async_update_data()
            return self

        async def async_refresh(self):
            self.data = await self._async_update_data()
            return self

        async def async_request_refresh(self):
            return await self.async_refresh()

        async def _async_update_data(self):  # pragma: no cover - stub
            return {}

_LOGGER = logging.getLogger(__name__)
_PARTIAL_FAILURE_WARN_MIN_COUNT = 3
_PARTIAL_FAILURE_WARN_MIN_RATIO = 0.2
_UNAVAILABLE_AFTER_CONSECUTIVE_FAILURES = 5


class PlumEcoventCoordinator(DataUpdateCoordinator):
    """Batch Modbus reads and fan out to entities."""

    def __init__(self, hass, manager, definitions: Iterable[Any], update_rate: int):
        super().__init__(
            hass,
            _LOGGER,
            name="plum_ecovent_data",
            update_interval=timedelta(seconds=update_rate),
        )
        self._manager = manager
        self._defs = list(definitions)
        self._cycle = 0
        self._logged_partial_failure = False
        self._logged_total_failure = False
        self._consecutive_read_failures: dict[str, int] = {}
        self._register_available: dict[str, bool] = {}

    @staticmethod
    def _key(defn: Any) -> str:
        stable_key = getattr(defn, "key", None) or getattr(defn, "name", "unknown")
        return f"{defn.__class__.__name__}:{defn.address}:{stable_key}"

    @staticmethod
    def _apply_filters(value: Any, filters: Any) -> Any:
        if not filters:
            return value
        filtered = value
        for item in filters:
            if not isinstance(item, dict):
                continue
            if "signed" in item:
                bits = item["signed"]
                if bits == 16:
                    try:
                        val = int(filtered)
                        if val >= 0x8000:
                            filtered = val - 0x10000
                        else:
                            filtered = val
                    except Exception:
                        continue
            if "multiply" in item:
                try:
                    filtered = filtered * item["multiply"]
                except Exception:
                    continue
        return filtered

    @staticmethod
    def _should_warn_partial_failure(failed_reads: int, total_reads: int) -> bool:
        if failed_reads >= _PARTIAL_FAILURE_WARN_MIN_COUNT:
            return True
        if total_reads <= 0:
            return False
        return (failed_reads / total_reads) >= _PARTIAL_FAILURE_WARN_MIN_RATIO

    async def _async_update_data(self) -> Dict[str, Any]:
        results: Dict[str, Any] = dict(self.data or {})
        self._cycle += 1
        successful_reads = 0
        failed_reads = 0
        failed_registers: list[str] = []
        has_previous_data = bool(results)

        if not hasattr(self, "_consecutive_read_failures"):
            self._consecutive_read_failures = {}
        if not hasattr(self, "_register_available"):
            self._register_available = {}

        for definition in self._defs:
            key = self._key(definition)
            is_register_available = bool(self._register_available.get(key, True))
            skip = getattr(definition, "skip_updates", None)
            if skip and key in results and (self._cycle % skip) != 1 and is_register_available:
                continue

            response = await self._manager.read_holding_registers(definition.address, 1)
            if response is None or not hasattr(response, "registers"):
                results[key] = results.get(key)
                failed_reads += 1
                previous_failures = int(self._consecutive_read_failures.get(key, 0))
                current_failures = previous_failures + 1
                self._consecutive_read_failures[key] = current_failures
                if current_failures >= _UNAVAILABLE_AFTER_CONSECUTIVE_FAILURES:
                    if self._register_available.get(key, True):
                        _LOGGER.warning(
                            "Register %s (%s) marked unavailable after %s consecutive read failures",
                            int(definition.address),
                            getattr(definition, "name", "unknown"),
                            current_failures,
                        )
                    self._register_available[key] = False
                if len(failed_registers) < 5:
                    failed_registers.append(f"{int(definition.address)}:{getattr(definition, 'name', 'unknown')}")
                continue

            raw = response.registers[0]
            if getattr(definition, "device_class", None) == "temperature":
                try:
                    if int(raw) >= 0x8000:
                        raw = int(raw) - 0x10000
                except Exception:
                    pass
            value = self._apply_filters(raw, getattr(definition, "filters", None))
            results[key] = value
            successful_reads += 1
            if int(self._consecutive_read_failures.get(key, 0)) >= _UNAVAILABLE_AFTER_CONSECUTIVE_FAILURES:
                _LOGGER.info(
                    "Register %s (%s) communication recovered",
                    int(definition.address),
                    getattr(definition, "name", "unknown"),
                )
            self._consecutive_read_failures[key] = 0
            self._register_available[key] = True

        if self._defs and successful_reads == 0:
            if not has_previous_data:
                if not self._logged_total_failure:
                    _LOGGER.error("Error fetching plum_ecovent_data data: All Modbus reads failed")
                    self._logged_total_failure = True
                self._logged_partial_failure = False
                raise UpdateFailed("All Modbus reads failed")

            if not self._logged_partial_failure:
                _LOGGER.warning(
                    "Coordinator lost contact with Modbus; keeping last known values for %s register(s)",
                    len(self._defs),
                )
                self._logged_partial_failure = True
            self._logged_total_failure = False
            return results

        if failed_reads:
            if not self._logged_partial_failure:
                total_reads = successful_reads + failed_reads
                log_message = "Coordinator partial failures: %s/%s reads failed; sample failed registers=%s"
                if self._should_warn_partial_failure(failed_reads, total_reads):
                    _LOGGER.warning(log_message, failed_reads, total_reads, failed_registers)
                else:
                    _LOGGER.info(log_message, failed_reads, total_reads, failed_registers)
                self._logged_partial_failure = True
            self._logged_total_failure = False
        else:
            if self._logged_partial_failure or self._logged_total_failure:
                _LOGGER.info("Modbus communication recovered; coordinator reads are stable again")
            self._logged_partial_failure = False
            self._logged_total_failure = False
        return results


def build_definition_key(defn: Any) -> str:
    """Helper exported for entities and tests to compute coordinator keys."""
    return PlumEcoventCoordinator._key(defn)


def coordinator_is_available(coordinator: Any) -> bool:
    """Return whether the coordinator has a successful last refresh."""
    if coordinator is None:
        return True
    return bool(getattr(coordinator, "last_update_success", True))


def coordinator_key_is_available(coordinator: Any, key: str) -> bool:
    """Return availability for a specific coordinator key/register."""
    if coordinator is None:
        return True

    if not coordinator_is_available(coordinator):
        return False

    register_available = getattr(coordinator, "_register_available", None)
    if not isinstance(register_available, dict):
        return True

    return bool(register_available.get(key, True))
