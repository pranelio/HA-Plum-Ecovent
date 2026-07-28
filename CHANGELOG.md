# Changelog

All notable changes to this project are documented in this file.

## [0.5.4] - 2026-07-28
### Fixed
- Fixed Modbus reconnect behavior so transient connection loss can recover automatically on the next poll instead of getting stuck behind a stale closed-client state.
- Preserved explicit shutdown semantics so an intentional close still prevents reconnects until the client is reopened.
- Reduced startup fragility by prewarming register metadata catalogs during module import in the executor path, avoiding event-loop-blocking YAML access during setup.
- Added regression coverage for the reconnect lifecycle and register-loader path.

## [0.5.3] - 2026-07-28
### Fixed
- Improved runtime availability handling so entities are marked unavailable after five consecutive Modbus read failures instead of indefinitely showing stale last-known values.
- Added per-register recovery handling so unavailable entities are retried during normal polling and automatically return to available after successful reads.
- Hardened climate fan/HVAC write flows to better tolerate transient power-on/write-path failures without raising user-facing automation-breaking exceptions.

## [0.5.2] - 2026-07-28
### Fixed
- Resolved climate HVAC/preset writes so they no longer fail outright when the ERV power-on step is temporarily unavailable, preventing automation breakage during transient Modbus issues.
- Improved coordinator resilience so temporary Modbus read failures preserve the last known values instead of dropping entity state immediately.
- Reduced startup fragility by making register-map access lazy and avoiding eager YAML loading during module import.
- Added regression coverage for the climate, coordinator, and register-loading paths to protect the fix going forward.

## [0.5.1] - 2026-03-07
### Fixed
- Improved climate control reliability for fan/HVAC/preset/humidity writes by waiting for coordinator refresh and verifying accepted register values after user changes.
- Ensured non-off climate mode changes power on the unit first (including `FAN_ONLY` and `AUTO`) before writing control registers.
- Added warning logs when climate entities are created with limited capabilities (missing fan modes, auto mode, boost preset, or humidity support) so unsupported controls are explicit in logs.
- Fixed fan-mode UX consistency by enforcing full fan-mode mapping (`off`, `low`, `medium`, `high`) when ERV fan controls are supported.

## [0.5.0] - 2026-03-07
### Added
- Added a capability-aware `climate` entity with HVAC mode (`AUTO`, `FAN_ONLY`), fan mode (`off`, `low`, `medium`, `high`), boost preset, and target humidity support.
- Added a Home Assistant `notify` entity for issue alarms with persistent notifications and automatic clear on recovery.
- Added protocol-first setup validation and register capability classification with persisted buckets for available, non-responding, and unsupported registers.

### Changed
- Promoted the `0.5.0` beta stream (`b1` through `b4`) to final release.
- Climate control now writes day/night comfort setpoints together and automatically powers on the ERV before enabling `AUTO` or `Boost` when needed.
- Removed standalone `Auto Mode` and `Boost` switch entities in favor of climate-native controls.
- Notification routing is now explicit through YAML metadata (`notification: true`), with notification-routed alarms excluded from normal device-page entities.
- Register map loading now uses a single packaged canonical YAML source.
- Options flow now constrains override actions to valid interactable entities and improves unavailable-selection handling.
- Setup and runtime diagnostics were refined with clearer progress states, bounded discovery timing, and less noisy partial-failure logging.

### Fixed
- Fixed climate platform setup crash by initializing the climate base entity (`entity_id` now available during add-entity flow).
- Fixed async safety issue in register metadata loading by avoiding event-loop blocking file import paths.
- Fixed setup robustness for partial/unsupported Modbus maps by separating unsupported vs non-responding responses and tightening timeout/retry behavior.
- Fixed modbus communication stability for noisy bridges with stricter response validation and retry/reconnect handling.

## [0.5.0-b4] - 2026-03-07
### Added
- Added a `climate` entity with read/write support for fan stages (`stage_1`, `stage_2`, `stage_3`) and target humidity.
- Added a Home Assistant `notify` entity that surfaces diagnostic alarm states (problem-class binary conditions only) as persistent notifications, including auto-dismiss on recovery.

### Changed
- Climate target temperature now writes both day and night comfort setpoint registers; current temperature/humidity and min/max temperature are sourced from canonical YAML-backed register metadata.
- Removed standalone `Auto Mode Enable` and `Boost Mode` switch entities because those controls are now handled by the climate entity (HVAC mode + preset mode).
- Notification routing is now explicit YAML metadata only (`notification: true`); entities marked for notifications are not created on the device page.
- Updated README and developer docs to document climate-mode behavior and explicit YAML-driven notify routing.
- Climate now turns the ERV on automatically before enabling `AUTO` HVAC mode or `Boost` preset when the unit is off, and climate capabilities are exposed dynamically based on safe available controls.

## [0.5.0-b3] - 2026-03-07
### Changed
- Updated release metadata to `0.5.0-b3` in `manifest.json` and `const.py`.
- Options flow entity override selection now enforces interactable entities only, using discovered/responding registers (or currently configured override entities when discovery snapshot is unavailable).
- Options flow now splits override actions by current state: force-enable shows only currently disabled entities; force-disable shows only currently enabled entities.

### Fixed
- Register map loading now uses a single packaged in-integration YAML file, preventing setup failures when `/config/docs/plum_modbus_register_map.yaml` is not present.
- Options flow now shows explicit feedback when no entity override candidates are available and rejects stale/unavailable override selections.
- Register metadata module import is now loaded through an async-safe executor path in config/setup flows, avoiding blocking file-open warnings on the Home Assistant event loop.
- Coordinator partial-read diagnostics now log minor single-register failures at info level and keep warning level for broader/high-ratio failures.

## [0.5.0-b2] - 2026-03-07
### Changed
- Switched default polling update rate to `5` seconds (`DEFAULT_UPDATE_RATE`) for new setups and fallback runtime behavior.
- Updated entity naming behavior to avoid duplicated integration prefixes in Home Assistant entity IDs by relying on entity names with `has_entity_name = True`.

### Fixed
- Removed noisy `pymodbus.logging` parser spam (unit-id mismatch and raw frame dump lines) via a targeted logger filter while keeping normal error logs.
- Added regression coverage for initial TCP setup fields, entity naming, and pymodbus noise-filter behavior.

## [0.5.0-b1] - 2026-03-07
### Added
- Protocol-first config flow: explicit connection type selection with `Modbus TCP` support and visible-but-disabled `Modbus RTU` path.
- Register capability classification during setup probe with persisted buckets: `available_registers`, `non_responding_registers`, and `unsupported_registers`.
- Modbus-level adapter validation step that combines TCP reachability with a bounded Modbus handshake/read sanity check.

### Changed
- Initial config flow now collects only required TCP connection inputs (`host`, `port`, `unit`); update interval and tuning remain in options flow.
- Setup discovery now treats explicit available-register snapshots (including empty snapshots) as authoritative, preventing fallback probing noise.
- Runtime payload now stores register support classification details for downstream setup/diagnostics use.
- Config-flow translations updated to reflect the new multi-step protocol flow and clearer verification messaging.
- Added an explicit transport seam in `ModbusClientManager` (`tcp` active now, `rtu` reserved for future implementation).
- Register capability probing now enforces a global discovery deadline and startup timeout guard to avoid long setup hangs.
- Options flow entity selection now aligns with discovered capabilities while preserving legacy override entries.
- Entity toggle choices now keep options-managed number settings hidden, preserving the options-only settings policy.
- Register definitions are now loaded from `docs/plum_modbus_register_map.yaml` (`integration.entities`) instead of duplicated hardcoded lists in `registers.py`.
- Integration entity entries now reference canonical top-level registers by name (`register`) with inherited address/unit/range metadata, reducing duplicated YAML fields.
- Integration entity display names in YAML were aligned with `docs/hvac_naming_conventions.md` (including corrected Extract/Exhaust label mapping).
- Added internal multi-group tags and icon metadata in the canonical register map for development-oriented filtering and future tooling.

### Fixed
- Verification now reports a dedicated `unit_no_response` path when adapter TCP connectivity succeeds but no Modbus response is returned for the selected address.
- Discovery/entity setup no longer creates opportunistic entities when setup explicitly determined no available registers.
- Coordinator partial-failure warnings now include sample failed registers to improve diagnostics versus generic count-only logs.
- Removed duplicate register-map markdown source in favor of the YAML canonical source.

## [0.4.3] - 2026-03-03
### Fixed
- Fixed config-flow progress state transitions so setup no longer gets stuck and now reliably reaches successful entry creation.
- Hardened Modbus TCP communication for noisy gateways by serializing requests and validating response unit/function before accepting payloads.
- Added retry/reconnect handling for mismatched or cross-framed responses to avoid request/response desynchronization loops.

### Changed
- Options flow entity selection now shows current values from coordinator data.
- Options flow current values now render with cleaner formatting and units where available.
- Updated integration version references to `0.4.3` in `manifest.json` and `const.py`.

## [0.4.2] - 2026-03-03
### Fixed
- Setup register probing now treats Modbus illegal-data/illegal-address exception responses as unsupported immediately, instead of repeatedly retrying those registers.
- Setup probing now treats timeout/no-response registers as non-working after bounded attempts and continues quickly.
- Removed retry amplification during setup probing by disabling nested client retries for probe requests.
- Reduced probe latency by using probe-specific timeout/backoff values, so setup completes faster on slow or partially supported devices.

### Changed
- Updated integration version references to `0.4.2` in `manifest.json` and `const.py`.

## [0.4.1] - 2026-03-03
### Changed
- Updated integration version references to `0.4.1` in `manifest.json` and `const.py`.
- Improved setup UX in config flow with active progress reporting during adapter verification and register probing, so long-running steps no longer appear stalled.
- Hardened Modbus reconnect behavior to force reconnect attempts during retry loops instead of being blocked by reconnect throttling.

### Fixed
- Setup now clearly reports the current running task while validation/probing is in progress.
- Reduced transient communication instability by improving read/write retry handling and reconnect flows in `modbus_client.py`.
- Treated unload-time request cancellation (`CancelledError` / pymodbus cancellation) as expected shutdown behavior to avoid false fault traces.
- Reduced coordinator warning noise by logging partial/total read failures on state transitions and adding explicit recovery logs when communication stabilizes.

## [0.4.0] - 2026-03-03
### Added
- Added local integration brand assets under `custom_components/plum_ecovent/brand/`:
	`icon.png`, `icon@2x.png`, `logo.png`, `logo@2x.png`, `dark_logo.png`, `dark_logo@2x.png`.

### Changed
- Updated integration version references to `0.4.0` in `manifest.json` and `const.py`.
- Aligned integration brand metadata to `plum_ecovent` for local brand asset resolution.
- Prepared release tag target `0.4.0` on `dev` branch.
- Refactored options flow to branch by task (`connection`, `optional entities`, and new `Device Settings`).
- Added grouped `Device Settings` sections for supply fan, exhaust fan, auto control, boost, and temperature values.
- Reduced device-page clutter by moving configurable number registers to options/services management instead of per-setting number entities.
- Redesigned initial setup into staged validation and discovery: adapter settings, reachability verification, then full register probing.
- Persisted discovered responding registers in config entry data and used them as the primary runtime discovery source.
- Replaced optional-only discovery behavior with unified entity selection across all definitions, with include/disable overrides applied consistently.
- Updated options flow entity management labels and behavior to reflect scanned entities rather than optional-only entities.

### Added
- Added `plum_ecovent.set_device_setting` service for automation-friendly writes to options-managed device settings.
- Added `custom_components/plum_ecovent/services.yaml` service descriptions.

## [0.3.0-b1] - 2026-03-02
### Added
- Diagnostics support via `diagnostics.py` for safer support troubleshooting.
- Complete config/options translation keys for validation and form labels.
- Optional entity metadata and helper catalog in `registers.py` to support model-dependent entity selection.
- Discovery summary logging (per platform and overall totals) during integration setup.
- Persistent optional entity selection settings in options flow (`optional entities to enable` / `optional entities to disable`).

### Changed
- Added `iot_class: local_polling` to integration metadata.
- Improved switch write behavior to read-modify-write when toggling bitmasked registers.
- Normalized number mode handling for Home Assistant compatibility.
- Improved coordinator behavior to report full read failures explicitly.
- Config flow connection validation now returns clearer reachability errors (`invalid_host`, `connection_refused`, `connection_timeout`).
- Options flow now supports updating connection settings (`host`, `port`, `name`) in addition to polling and unit settings.
- Optional entity discovery now applies user overrides and stores the discovered entity list for runtime setup.
- Platform setup now uses saved discovered definitions only; undiscovered entities are not created.

### Fixed
- Removed duplicate sensor register definition to prevent duplicate entities.
- Aligned release metadata and version references with `0.3.0-b1`.
- Optional entities manually enabled by the user are treated the same as automatically discovered entities (no explicit forced-state labeling).

## [0.2.0]
### Added
- Added options flow to adjust `update_rate` and `unit` after setup, with entry reloads.
- Implemented DataUpdateCoordinator polling; entities pull from coordinator and expose availability.
- Added connectivity check in config flow.

### Changed
- Hardened Modbus client with signature fallbacks, retries/backoff/timeouts, and cancellation-safe shutdown.
- README refreshed for HACS install/config/usage.

### Fixed
- Unique IDs now slugged with index to avoid collisions; migration notes added to README.
