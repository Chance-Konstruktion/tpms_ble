# Vehicle grouping: required follow-up design

## Status

Vehicle grouping is intentionally **not implemented** by the current PR patch. The proposed implementation was removed because it cannot provide the documented behavior with the integration's current one-config-entry-per-Bluetooth-sensor architecture.

This note records the blockers and acceptance criteria for a future implementation. It is intended to prevent a partial fix from reintroducing a feature that looks configured but does not group entities reliably.

## Verified blockers

1. **Config-entry ownership prevents a shared device across the current entries.** The Bluetooth config flow calls `async_set_unique_id(discovery_info.address)`, so each sensor is a separate config entry. Home Assistant 2026.12.0 scopes device lookup/creation in `DeviceRegistry._async_get_or_create_from_info` by `config_entry_id`. Reusing the same vehicle identifier from different sensor entries therefore creates separate device records rather than one shared vehicle device.

2. **The proposed identifier shape is invalid.** `DeviceInfo.identifiers` is typed as a set of two-item tuples `(domain, identifier)`. The proposed `(DOMAIN, "vehicle", vehicle)` tuple does not match that API contract. A deterministic vehicle identifier alone does not solve blocker 1.

3. **Wheel area is device-level metadata.** `suggested_area` belongs to `DeviceInfo`, not an individual entity. A single shared vehicle device cannot simultaneously carry a different suggested area for each wheel. A future design must explicitly choose a model such as a vehicle parent device with per-wheel child devices, or another supported entity/area mapping.

4. **The OptionsFlow constructor is incompatible with current Home Assistant.** `OptionsFlow.config_entry` is a read-only property populated by the flow manager and is not available during `__init__`. Assigning `self.config_entry = config_entry` raises. A handler should not override this property; access `self.config_entry` inside the flow step after initialization.

5. **The options schema was incomplete.** It only restored the current wheel position, not the current vehicle name, so saving the form could silently discard the existing vehicle assignment.

6. **Entity-class mutation is fragile.** Reassigning `entity.__class__` and replacing `entity_description` after the passive processor creates the entity is not a supported grouping mechanism and risks diverging from the processor's entity key and unique-ID lifecycle.

## Required architecture work

- Move the vehicle and its sensor membership under a common Home Assistant config-entry ownership boundary. Evaluate one config entry per vehicle with sensor members managed by that entry, or a root config entry with vehicle subentries. Do not rely on equal identifiers across separate sensor config entries.
- Preserve the Bluetooth address as the stable identity for each sensor and its entities. Define an explicit migration path for installations that already have one config entry per sensor; do not silently merge or delete existing entries.
- Decide the device model before implementing areas. If wheel-specific placement is required, model wheels as child devices (or use another Core-supported per-entity area mechanism); do not assign a wheel-specific `suggested_area` to a device shared by all wheels.
- Use Home Assistant's supported entity/device APIs. Do not mutate entity classes after construction.
- Implement the OptionsFlow using the managed `config_entry` property and pre-populate both vehicle and wheel position values.
- Keep ungrouped single-sensor setup working exactly as before.

## Acceptance criteria

- Two or more sensors assigned to one vehicle resolve to the intended single vehicle parent in the Home Assistant device registry, not merely to devices with equal names.
- Different vehicles remain isolated, and each sensor retains stable unique IDs and history through options changes and reloads.
- Wheel positions are represented independently without conflicting device-level area metadata.
- Existing installations have a tested, reversible migration path.
- Tests cover Bluetooth discovery, manual device selection, grouping, regrouping, clearing an assignment, reloads, device-registry ownership, entity unique IDs, and the supported area/device hierarchy.
- HACS validation and Home Assistant Hassfest both pass in CI; tests run against the supported Home Assistant version.

## Verification references

- [Home Assistant 2026.12.0 config entries](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/config_entries.py)
- [Home Assistant 2026.12.0 device registry](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/helpers/device_registry.py)
- [Original proposed PR](https://github.com/Chance-Konstruktion/tpms_ble/pull/1)
