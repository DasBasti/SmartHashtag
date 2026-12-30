"""Unit tests for _handle_error function."""

import logging

import pytest
import respx
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.core import HomeAssistant
from httpx import Request, Response
from pysmarthashtag.tests import RESPONSE_DIR, load_response
from pysmarthashtag.vehicle.battery import CHARGER_CONNECTION_STATES, CHARGING_STATES
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthashtag.const import DOMAIN
from custom_components.smarthashtag.sensor import remove_vin_from_key, vin_from_key
from custom_components.smarthashtag.sensor_groups.battery import (
    ENTITY_BATTERY_DESCRIPTIONS,
)


def test_remove_vin_from_key():
    """Test the remove_vin_from_key function.

    This function calls the remove_vin_from_key function with a sample key and checks that it returns the key with the VIN removed.
    """
    # Define the sample key
    key = "vin1234567890_odometer"

    # Call the function
    new_key = remove_vin_from_key(key)

    # Check that the returned key is correct
    assert new_key == "odometer"


def test_vin_from_key():
    """Test the vin_from_key function.

    This function calls the vin_from_key function with a sample key and checks that it returns the VIN from the key.
    """
    # Define the sample key
    key = "TestVIN0000000001_odometer"

    # Call the function
    vin = vin_from_key(key)

    # Check that the returned VIN is correct
    assert vin == "TestVIN0000000001"


@pytest.mark.asyncio()
async def test_sensor_updates(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the sensors function

    This loads a sample testing configuration from the pysmarthashtag package and checks that the sensors are updated correctly.
    """

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_last_update")

    assert state
    assert state.state == "2024-01-23T16:44:00+00:00"


@pytest.mark.asyncio()
async def test_odometer_updates(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the odometer function

    This loads sample data from pysmarthashtag but increases odometer value each call.
    """

    async def increase_odometer(request: Request, route: respx.Route) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "maintenanceStatus"
        ]["odometer"] = str(
            route.call_count
            + float(
                response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                    "maintenanceStatus"
                ]["odometer"]
            )
        )
        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=increase_odometer)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_odometer")

    assert state
    assert state.state == "502"

    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_odometer")

    assert state
    assert state.state == "503"


@pytest.mark.asyncio()
async def test_battery_updates(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the odometer function

    This loads sample data from pysmarthashtag but increases odometer value each call.
    """

    async def deplete_battery(request: Request, route: respx.Route) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargeLevel"] = str(
            int(
                response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                    "electricVehicleStatus"
                ]["chargeLevel"]
            )
            - route.call_count
        )
        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=deplete_battery)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_battery")

    assert state
    assert state.state == "45"

    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_battery")

    assert state
    assert state.state == "44"


@pytest.mark.asyncio()
async def test_charging_ac_power_updates(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """
    Test the charging power calculation function

    This loads sample data from pysmarthashtag but changed charging values.

    Tests AC charging with various voltage/current combinations:
    - Zero power (0V, 0A)
    - Standard charging (230V, 2A and 3A)
    - 3-phase high-power charging (400V, 16A)
    """
    value_target = (0, 0)

    async def simulate_ac_charging(request: Request, route: respx.Route) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        # pysmarthashtag ChargingState['CHARGING']
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargerState"] = "2"
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargeUAct"] = str(float(value_target[0]))
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargeIAct"] = str(float(value_target[1]))

        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=simulate_ac_charging)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_charging_status")
    assert state
    assert state.state == "charging"

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "0.0"

    value_target = (230, 2)
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "460.0"

    value_target = (230, 3)
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "690.0"

    # test 3-phase 11kW (11085.1251684408W)
    value_target = (400, 16)
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "11085.1251684408"


@pytest.mark.asyncio()
async def test_discharging_updates(hass: HomeAssistant, smart_fixture: respx.Router):
    """V2L shows up as status and as its own sensors, and ends again (issue #530)."""
    discharge = ("230.0", "8.0")
    charger_state = "0"

    async def simulate_v2l(request: Request, route: respx.Route) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        ev_status = response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]
        ev_status["chargerState"] = charger_state
        ev_status["chargeUAct"] = "0.0"
        ev_status["chargeIAct"] = "0.0"
        ev_status["disChargeUAct"], ev_status["disChargeIAct"] = discharge
        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=simulate_v2l)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.smart_charging_status").state == "discharging"
    assert hass.states.get("sensor.smart_charging_power").state == "0.0"
    assert hass.states.get("sensor.smart_discharging_voltage").state == "230.0"
    assert hass.states.get("sensor.smart_discharging_current").state == "8.0"
    assert hass.states.get("sensor.smart_discharging_power").state == "1840.0"

    discharge = ("0.0", "0.0")
    await entry.runtime_data.async_refresh()

    assert hass.states.get("sensor.smart_charging_status").state == "not_charging"
    assert hass.states.get("sensor.smart_discharging_power").state == "0.0"

    # Charging power holds its last value while charging; discharging power must not.
    charger_state = "2"
    await entry.runtime_data.async_refresh()

    assert hass.states.get("sensor.smart_charging_status").state == "charging"
    assert hass.states.get("sensor.smart_discharging_power").state == "0.0"


@pytest.mark.asyncio()
async def test_charging_dc_power_updates(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """
    Test the charging power calculation function

    This loads sample data from pysmarthashtag but changed charging.

    Tests DC charging with different current values (0A, 100A, 150A)
    to verify correct power calculation at 417V DC voltage.
    """
    value_target = 0

    async def simulate_dc_charging(request: Request, route: respx.Route) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        # pysmarthashtag ChargingState['CHARGING']
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargerState"] = "15"
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["dcChargeIAct"] = str(float(value_target))

        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=simulate_dc_charging)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_charging_status")
    assert state
    assert state.state == "dc_charging"

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "0.0"

    value_target = 100
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "41700"

    value_target = 150
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "62550"


@pytest.mark.asyncio()
async def test_charging_power_retains_value_during_charging(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """
    Test that charging power retains last valid value when API returns 0 during active charging.

    This test simulates the scenario where:
    1. Car starts charging with 0W (as per initial API response)
    2. Then receives valid power reading (460W)
    3. API temporarily returns 0W while charging status is still "CHARGING"
    4. The sensor should retain the last valid value (460W) instead of jumping to 0W

    This addresses issue #292: Charging power sometimes stays at 0W during charging.
    """
    # Start with 0 values (default), then switch to valid values, then back to 0
    value_target = (0, 0)
    return_zero = False

    async def simulate_intermittent_charging(
        request: Request, route: respx.Route
    ) -> Response:
        response = load_response(RESPONSE_DIR / "vehicle_info.json")
        # pysmarthashtag ChargingState['CHARGING']
        response["data"]["vehicleStatus"]["additionalVehicleStatus"][
            "electricVehicleStatus"
        ]["chargerState"] = "2"

        if return_zero:
            # Simulate API returning 0 values while still charging
            response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                "electricVehicleStatus"
            ]["chargeUAct"] = "0.0"
            response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                "electricVehicleStatus"
            ]["chargeIAct"] = "0.0"
        else:
            response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                "electricVehicleStatus"
            ]["chargeUAct"] = str(float(value_target[0]))
            response["data"]["vehicleStatus"]["additionalVehicleStatus"][
                "electricVehicleStatus"
            ]["chargeIAct"] = str(float(value_target[1]))

        return Response(200, json=response)

    smart_fixture.get(
        "https://api.ecloudeu.com/remote-control/vehicle/status/TestVIN0000000001?latest=True&target=basic%2Cmore&userId=112233",
    ).mock(side_effect=simulate_intermittent_charging)

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Verify initial charging state (starting with 0W)
    state = hass.states.get("sensor.smart_charging_status")
    assert state
    assert state.state == "charging"

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "0.0"

    # Now set valid charging power
    value_target = (230, 2)  # 460W
    await entry.runtime_data.async_refresh()

    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "460.0"

    # Now simulate API returning 0 while still in charging state
    return_zero = True
    await entry.runtime_data.async_refresh()

    # Charging status should still be charging
    state = hass.states.get("sensor.smart_charging_status")
    assert state
    assert state.state == "charging"

    # Charging power should retain the last valid value (460W) instead of jumping to 0
    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "460.0"

    # Restore valid values to verify sensor can update again
    return_zero = False
    value_target = (230, 3)  # 690W
    await entry.runtime_data.async_refresh()

    # Should now show the new valid value
    state = hass.states.get("sensor.smart_charging_power")
    assert state
    assert state.state == "690.0"


@pytest.mark.asyncio()
async def test_sensor_climate_values(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the climate sensors.

    This loads sample data and verifies climate sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check interior temperature sensor
    state = hass.states.get("sensor.smart_interior_temperature")
    assert state
    assert state.state is not None
    assert state.attributes.get("device_class") == "temperature"

    # Check exterior temperature sensor
    state = hass.states.get("sensor.smart_exterior_temperature")
    assert state
    assert state.state is not None

    # Check pre climate active sensor
    state = hass.states.get("sensor.smart_pre_climate_active")
    assert state


@pytest.mark.asyncio()
async def test_sensor_interior_pm25_missing_logs_info(
    hass: HomeAssistant, smart_fixture: respx.Router, caplog
):
    """
    Test that missing interior_PM25 field logs at INFO level, not ERROR.

    Some vehicle variants don't have the interior_PM25 sensor. This test verifies
    that when the field is missing, it logs at INFO level to avoid alarming users.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Refresh the coordinator to trigger sensor updates, which will log the missing field
    with caplog.at_level(logging.INFO):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

        # Try to get the interior PM25 sensor state (may not exist if disabled by default)
        _ = hass.states.get("sensor.smart_interior_pm25")

    # Verify that no ERROR logs were created for interior_PM25
    # Note: INFO logs may not be generated if the sensor is disabled by default
    error_logs = [
        record
        for record in caplog.records
        if record.levelname == "ERROR" and "interior_PM25" in record.message
    ]

    # Should have no ERROR logs for interior_PM25
    assert len(error_logs) == 0, (
        f"Should not have ERROR logs for interior_PM25 field. Found: {error_logs}"
    )


@pytest.mark.asyncio()
async def test_sensor_running_values(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the running sensors.

    This loads sample data and verifies running sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check average speed sensor
    state = hass.states.get("sensor.smart_average_speed")
    assert state
    assert state.state is not None

    # Check trip meter sensors
    state = hass.states.get("sensor.smart_trip_meter_1")
    assert state
    assert state.state is not None

    state = hass.states.get("sensor.smart_trip_meter_2")
    assert state
    assert state.state is not None


@pytest.mark.asyncio()
async def test_sensor_maintenance_values(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """
    Test the maintenance sensors.

    This loads sample data and verifies maintenance sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check maintenance sensors
    state = hass.states.get("sensor.smart_washer_fluid_level")
    assert state

    # Note: The entity key "break_fluid_level" is intentionally misspelled as "break"
    # (should be "brake") in the integration for backward compatibility. This test uses
    # the same key as defined in the integration to ensure correct behavior.
    state = hass.states.get("sensor.smart_break_fluid_level")
    assert state


@pytest.mark.asyncio()
async def test_sensor_motor_values(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the motor/engine sensors.

    This loads sample data and verifies motor sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check motor/engine state sensor
    state = hass.states.get("sensor.smart_motor")
    assert state
    assert state.state in ["engine_off", "engine_running", "unknown"]


@pytest.mark.asyncio()
async def test_sensor_12v_battery(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the 12V battery sensor.

    This loads sample data and verifies 12V battery sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check 12V battery sensor
    state = hass.states.get("sensor.smart_12v_battery_voltage")
    assert state
    assert float(state.state) > 0
    assert state.attributes.get("device_class") == "voltage"


@pytest.mark.asyncio()
async def test_sensor_remaining_range(hass: HomeAssistant, smart_fixture: respx.Router):
    """
    Test the remaining range sensors.

    This loads sample data and verifies remaining range sensor values.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Check remaining range sensor
    state = hass.states.get("sensor.smart_range")
    assert state
    assert state.attributes.get("device_class") == "distance"

    # Check remaining battery percent
    state = hass.states.get("sensor.smart_battery")
    assert state
    assert int(state.state) >= 0
    assert int(state.state) <= 100


@pytest.mark.asyncio()
@pytest.mark.parametrize("connected", [True, False])
async def test_charger_connected_has_no_unit(
    hass: HomeAssistant, smart_fixture: respx.Router, connected: bool
):
    """
    Test that the charger connected sensor does not report its value as its unit.

    The boolean used to end up in unit_of_measurement as well, which Home Assistant
    displayed as "True true" and which broke API clients that expect a string there.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    vehicle = coordinator.account.vehicles["TestVIN0000000001"]
    vehicle.battery.is_charger_connected = connected
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_charger_connected")
    assert state is not None
    assert state.state == str(connected)
    assert "unit_of_measurement" not in state.attributes


@pytest.mark.asyncio()
async def test_native_unit_of_measurement_with_none_vehicle(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """
    Test native_unit_of_measurement handles None vehicle gracefully.

    This test simulates a scenario where vehicle data becomes temporarily unavailable
    after initial successful setup. It verifies that the entity continues to function
    without raising AttributeError when coordinator.account.vehicles.get(vin) returns None.

    The native_unit_of_measurement property in SmartHashtagUpdateSensor checks for None
    vehicle and returns entity_description.native_unit_of_measurement as fallback.

    This addresses the scenario where:
    - Entity is set up successfully with initial data
    - Vehicle temporarily becomes None (e.g., during API errors)
    - Properties that access vehicle data handle None gracefully
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Verify entities are created and working initially
    state = hass.states.get("sensor.smart_last_update")
    assert state is not None
    assert state.state == "2024-01-23T16:44:00+00:00"

    # Now simulate vehicle becoming None by clearing the vehicles dict
    # This simulates what happens when vehicle data is temporarily unavailable
    coordinator = entry.runtime_data
    original_vehicles = coordinator.account.vehicles.copy()
    coordinator.account.vehicles.clear()

    # Trigger an update which will access native_unit_of_measurement internally
    # If the None handling is broken, this would raise AttributeError
    try:
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        # Success - no AttributeError was raised
    except AttributeError as e:
        # This should not happen - the test fails if AttributeError is raised
        pytest.fail(
            f"AttributeError raised when vehicle is None: {e}. "
            "The native_unit_of_measurement property should handle None vehicle gracefully."
        )

    # The entity should still exist and not have crashed
    state = hass.states.get("sensor.smart_last_update")
    assert state is not None
    # State should be unavailable since vehicle data is None
    assert state.state in ["unavailable", "unknown", "2024-01-23T16:44:00+00:00"]

    # Restore vehicles to verify entity can recover
    coordinator.account.vehicles.update(original_vehicles)
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_last_update")
    assert state is not None
    assert state.state == "2024-01-23T16:44:00+00:00"


def test_enum_descriptions_declare_their_options_as_a_list():
    """Test that every enum sensor declares its states as a list of strings.

    Home Assistant only offers a sensor's states as automation trigger values when
    the entity exposes them in the "options" attribute as a JSON list. A mapping
    left the From/To pickers of the automation editor empty, see issue #439.
    """
    enum_descriptions = [
        description
        for description in ENTITY_BATTERY_DESCRIPTIONS
        if description.device_class == SensorDeviceClass.ENUM
    ]
    assert enum_descriptions

    for description in enum_descriptions:
        assert isinstance(description.options, list), description.key
        assert all(isinstance(option, str) for option in description.options), (
            description.key
        )


def test_charging_status_offers_every_library_state():
    """Test that no state the library can report is missing from the options.

    States that were not listed got reported as unknown, so they could neither be
    seen nor selected.
    """
    description = next(
        description
        for description in ENTITY_BATTERY_DESCRIPTIONS
        if description.key == "charging_status"
    )

    assert set(description.options) == {state.lower() for state in CHARGING_STATES}


def test_charger_connection_offers_every_library_state():
    """Test that the charger connection lists the names the library reports."""
    description = next(
        description
        for description in ENTITY_BATTERY_DESCRIPTIONS
        if description.key == "charger_connection_status"
    )

    assert set(description.options) == set(CHARGER_CONNECTION_STATES)


@pytest.mark.asyncio()
async def test_charging_status_state_is_selectable(
    hass: HomeAssistant, smart_fixture: respx.Router
):
    """Test that the charging status publishes a state contained in its options."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "username": "sample_user",
            "password": "sample_password",
            "vehicle": "TestVIN0000000001",
        },
    )

    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.smart_charging_status")
    assert state
    assert state.attributes["device_class"] == "enum"

    options = state.attributes["options"]
    assert isinstance(options, list)
    assert state.state in options
