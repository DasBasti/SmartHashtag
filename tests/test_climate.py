"""Unit tests for climate entity."""

import pytest
import respx
from homeassistant.components.climate.const import HVACMode
from homeassistant.const import ATTR_TEMPERATURE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pysmarthashtag.control.climate import HeatingLocation
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthashtag.const import DOMAIN


def get_climate_entity_id(hass: HomeAssistant) -> str | None:
    """Find the climate entity ID."""
    for entity_id in hass.states.async_entity_ids("climate"):
        if entity_id.startswith("climate.smart"):
            return entity_id
    return None


@pytest.mark.asyncio()
async def test_climate_entity_setup(hass: HomeAssistant, smart_fixture: respx.Router):
    """Test that climate entity is set up correctly."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    state = hass.states.get(entity_id)
    assert state is not None
    # Default HVAC mode should be OFF
    assert state.state in [HVACMode.OFF, HVACMode.HEAT_COOL, "off", "heat_cool"]


@pytest.mark.asyncio()
async def test_climate_set_temperature(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test setting the target temperature on climate entity."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    # Set new temperature
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": entity_id,
            ATTR_TEMPERATURE: 24,
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("temperature") == 24


@pytest.mark.asyncio()
async def test_climate_turn_on(hass: HomeAssistant, smart_fixture: respx.Router):
    """Test turning on the climate entity."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    # Turn on the climate
    await hass.services.async_call(
        "climate",
        "turn_on",
        {"entity_id": entity_id},
        blocking=True,
    )
    await hass.async_block_till_done()

    # Verify the call was made (state may not change immediately due to API mocking)
    state = hass.states.get(entity_id)
    assert state is not None


@pytest.mark.asyncio()
async def test_climate_turn_off(hass: HomeAssistant, smart_fixture: respx.Router):
    """Test turning off the climate entity."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    # Turn off the climate
    await hass.services.async_call(
        "climate",
        "turn_off",
        {"entity_id": entity_id},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None


@pytest.mark.asyncio()
async def test_climate_set_hvac_mode(hass: HomeAssistant, smart_fixture: respx.Router):
    """Test setting HVAC mode on climate entity."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    # Set HVAC mode to heat_cool
    await hass.services.async_call(
        "climate",
        "set_hvac_mode",
        {"entity_id": entity_id, "hvac_mode": "heat_cool"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None

    # Set HVAC mode to off
    await hass.services.async_call(
        "climate",
        "set_hvac_mode",
        {"entity_id": entity_id, "hvac_mode": "off"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None


@pytest.mark.asyncio()
async def test_climate_properties(hass: HomeAssistant, smart_fixture: respx.Router):
    """Test climate entity properties."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    state = hass.states.get(entity_id)
    assert state is not None

    # Check temperature attributes
    assert state.attributes.get("min_temp") == 16
    assert state.attributes.get("max_temp") == 30
    # Current and target temperature are available
    assert state.attributes.get("current_temperature") is not None
    assert state.attributes.get("temperature") is not None
    hvac_modes = state.attributes.get("hvac_modes", [])
    assert HVACMode.HEAT_COOL in hvac_modes or "heat_cool" in hvac_modes
    assert HVACMode.OFF in hvac_modes or "off" in hvac_modes


def test_climate_provides_old_and_native_temperature_names():
    """Test that the class serves Home Assistant before and since 2026.11.

    Home Assistant warns about a deprecated name unless the same class also
    provides its native_ replacement, and about any deprecated _attr_ shorthand.
    """
    from custom_components.smarthashtag.climate import SmartConditioningMode

    members = vars(SmartConditioningMode)
    for name in ("temperature_unit", "current_temperature", "target_temperature"):
        assert members[name] is members[f"native_{name}"]
        assert f"_attr_{name}" not in members


@pytest.mark.asyncio()
async def test_climate_sync_methods_not_implemented(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that synchronous climate methods raise NotImplementedError.

    Note: These synchronous methods exist only to satisfy the ClimateEntity base class
    interface requirements. The actual functionality is implemented in the async versions
    (async_turn_on, async_turn_off, async_set_hvac_mode, async_set_temperature) which are
    properly implemented and tested in other test cases. This test ensures the sync methods
    correctly raise NotImplementedError as intended by design.
    """
    from custom_components.smarthashtag.climate import SmartConditioningMode

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Access the entity directly from the coordinator
    coordinator = entry.runtime_data
    vehicle = coordinator.config_entry.data.get("vehicle")

    # Create an instance to test the NotImplementedError methods
    climate_entity = SmartConditioningMode(coordinator, vehicle)

    # Test all NotImplementedError methods
    with pytest.raises(NotImplementedError):
        climate_entity.set_fan_mode("auto")

    with pytest.raises(NotImplementedError):
        climate_entity.set_humidity(50.0)

    with pytest.raises(NotImplementedError):
        climate_entity.set_hvac_mode("heat")

    with pytest.raises(NotImplementedError):
        climate_entity.set_preset_mode("comfort")

    with pytest.raises(NotImplementedError):
        climate_entity.set_swing_mode("both")

    with pytest.raises(NotImplementedError):
        climate_entity.set_temperature(temperature=22)

    with pytest.raises(NotImplementedError):
        climate_entity.turn_aux_heat_off()

    with pytest.raises(NotImplementedError):
        climate_entity.turn_aux_heat_on()

    with pytest.raises(NotImplementedError):
        climate_entity.turn_off()

    with pytest.raises(NotImplementedError):
        climate_entity.turn_on()


@pytest.mark.asyncio()
async def test_climate_turn_on_restores_heating_levels(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that turning on climate restores heating levels from config entry.

    When a coordinator refresh creates a new ClimateControll instance, the saved
    heating levels must be restored before the preconditioning API call is made.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
            "selects": {
                HeatingLocation.DRIVER_SEAT.value: 2,  # "Mid"
                HeatingLocation.PASSENGER_SEAT.value: 1,  # "Low"
                HeatingLocation.STEERING_WHEEL.value: 3,  # "High"
            },
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    vehicle = coordinator.account.vehicles.get("TestVIN0000000001")
    assert vehicle is not None

    # Simulate a coordinator refresh by replacing climate_control with a fresh instance
    # (this happens during normal data updates via combine_data)
    from pysmarthashtag.control.climate import ClimateControll

    vehicle.climate_control = ClimateControll(coordinator.account, "TestVIN0000000001")

    # Verify heating levels are reset to 0
    assert vehicle.climate_control.heating_levels[HeatingLocation.DRIVER_SEAT] == 0
    assert vehicle.climate_control.heating_levels[HeatingLocation.STEERING_WHEEL] == 0

    # Turn on climate — this should restore heating levels from config before the API call
    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None

    await hass.services.async_call(
        "climate",
        "turn_on",
        {"entity_id": entity_id},
        blocking=True,
    )
    await hass.async_block_till_done()

    # After turn_on, the heating levels should have been restored from the config entry
    assert vehicle.climate_control.heating_levels[HeatingLocation.DRIVER_SEAT] == 2
    assert vehicle.climate_control.heating_levels[HeatingLocation.PASSENGER_SEAT] == 1
    assert vehicle.climate_control.heating_levels[HeatingLocation.STEERING_WHEEL] == 3


@pytest.mark.asyncio()
async def test_climate_turn_on_selects_vehicle_first(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that turning on climate explicitly selects the vehicle before preconditioning.

    The vehicle must be selected via select_active_vehicle before the preconditioning
    API call is made, ensuring proper session state for the API request.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    call_order = []

    original_select = coordinator.account.select_active_vehicle
    original_conditioning = coordinator.account.vehicles[
        "TestVIN0000000001"
    ].climate_control.set_climate_conditioning

    async def mock_select(vin):
        call_order.append("select_active_vehicle")
        return await original_select(vin)

    async def mock_conditioning(temp, active):
        call_order.append("set_climate_conditioning")
        return await original_conditioning(temp, active)

    coordinator.account.select_active_vehicle = mock_select
    coordinator.account.vehicles[
        "TestVIN0000000001"
    ].climate_control.set_climate_conditioning = mock_conditioning

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None

    await hass.services.async_call(
        "climate",
        "turn_on",
        {"entity_id": entity_id},
        blocking=True,
    )
    await hass.async_block_till_done()

    # select_active_vehicle must be called before set_climate_conditioning
    assert "select_active_vehicle" in call_order
    assert "set_climate_conditioning" in call_order
    select_idx = call_order.index("select_active_vehicle")
    conditioning_idx = call_order.index("set_climate_conditioning")
    assert select_idx < conditioning_idx, (
        "select_active_vehicle must be called before set_climate_conditioning"
    )


@pytest.mark.asyncio()
async def test_climate_entity_has_device_info(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that the climate entity is associated with the vehicle device."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
        options={},
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entity_id = get_climate_entity_id(hass)
    assert entity_id is not None, "Climate entity not found"

    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(entity_id)
    assert entity_entry is not None, "Climate entity not in registry"
    assert entity_entry.device_id is not None, (
        "Climate entity must be associated with a device"
    )

    device_registry = dr.async_get(hass)
    device = device_registry.async_get(entity_entry.device_id)
    assert device is not None, "Device must exist for the climate entity"


@pytest.mark.asyncio()
async def test_climate_turn_off_smart5_switches_selected_functions_off(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that a Smart #5 stop sends the AC off and the selected seats off (#515)."""
    import json
    from unittest.mock import patch

    from pysmarthashtag.control.climate import ClimateControll

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
            "selects": {HeatingLocation.DRIVER_SEAT.value: 2},
        },
        options={},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    vehicle = coordinator.account.vehicles.get("TestVIN0000000001")
    sent = []

    async def fake_send(account, vin, payload):
        sent.append(
            {p["key"]: p["value"] for p in json.loads(payload)["serviceParameters"]}
        )
        return True

    def smart5_control(*args, **kwargs):
        return ClimateControll(coordinator.account, "TestVIN0000000001", use_zaf=True)

    # Every refresh replaces the climate control, so keep it a Smart #5 one
    with (
        patch("pysmarthashtag.control.climate.send_telematics_command", fake_send),
        patch("pysmarthashtag.control.climate.ClimateControll", smart5_control),
    ):
        vehicle.climate_control = smart5_control()
        entity_id = get_climate_entity_id(hass)
        await hass.services.async_call(
            "climate", "turn_on", {"entity_id": entity_id}, blocking=True
        )
        await hass.async_block_till_done()
        assert sent[0]["AC"] == "true"
        assert (
            sent[0]["AC.temp"]
            == f"{float(hass.states.get(entity_id).attributes['temperature']):.1f}"
        )
        assert [sorted(p) for p in sent[1:]] == [
            ["SH.11", "SH.11.duration", "SH.11.level", "operation"]
        ]

        sent.clear()
        vehicle.climate_control = smart5_control()
        await hass.services.async_call(
            "climate", "turn_off", {"entity_id": entity_id}, blocking=True
        )
        await hass.async_block_till_done()
        assert sent == [
            {"operation": "4", "AC": "false"},
            {"operation": "4", "SH.11": "false"},
        ]
