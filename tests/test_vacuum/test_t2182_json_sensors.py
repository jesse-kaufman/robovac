"""Tests for T2182 (L35 Hybrid+) sensors read from base64 JSON datapoints."""
import base64
import json
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorExtraStoredData,
    SensorStateClass,
)
from homeassistant.const import EntityCategory

from custom_components.robovac.binary_sensor import RobovacJsonBinarySensor
from custom_components.robovac.const import CONF_VACS, DOMAIN
from custom_components.robovac.select import RobovacFanSpeedSelect
from custom_components.robovac.json_sensor import extract, json_sensors
from custom_components.robovac.switch import async_setup_entry
from custom_components.robovac.vacuum import RoboVacEntity
from custom_components.robovac.vacuums import ROBOVAC_MODELS


def encode(data: Any) -> str:
    return base64.b64encode(json.dumps(data).encode()).decode()


@pytest.mark.parametrize(
    ("data", "path", "expected"),
    [
        ({"hardware": {"voltage": 16.2749996}}, ("hardware", "voltage"), 16.27),
        ({"value": [{"mode": "UVC", "switch": False}]}, ("value", "mode=UVC", "switch"), "off"),
        ({"value": []}, ("value", "mode=UVC", "switch"), None),
        ({}, ("hardware", "voltage"), None),
    ],
)
def test_extract(data: Any, path: tuple[str, ...], expected: Any) -> None:
    assert extract(encode(data), path) == expected


def test_extract_ignores_invalid_payload() -> None:
    assert extract("not base64 json", ("value",)) is None


def test_t2182_sensor_ids_are_unique() -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    ids = [sensor.unique_id for sensor in sensors]
    assert ids and len(ids) == len(set(ids))


@pytest.mark.parametrize(
    ("level", "expected"),
    [("1", "Every clean"), ("2", "Every other clean"), ("9", None)],
)
async def test_auto_empty_names(level: str, expected: str | None) -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    sensor = next(s for s in sensors if s.unique_id == "abc_collect_mode")
    raw = encode({"value": [{"mode": "CollectMode", "level": level}]})
    vacuum = type("Vacuum", (), {"tuyastatus": {"112": raw}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.native_value == expected


def test_t2182_sensor_types() -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    by_id = {sensor.unique_id: sensor for sensor in sensors}

    assert by_id["abc_voltage"].device_class == SensorDeviceClass.VOLTAGE
    assert by_id["abc_voltage"].entity_category == EntityCategory.DIAGNOSTIC
    assert by_id["abc_total_time"].state_class == SensorStateClass.TOTAL_INCREASING
    assert by_id["abc_water_mode"].device_class == SensorDeviceClass.ENUM


@pytest.mark.parametrize(
    ("suffix", "key", "used", "expected"),
    [
        ("filter_remaining", "FM", 18, 182),
        ("rolling_brush_remaining", "RB", 18, 232),
        ("side_brush_remaining", "SB", 19, 231),
        ("sensor_remaining", "SS", 20, 15),
        ("sensor_remaining", "SS", 40, 0),
    ],
)
async def test_hours_remaining(suffix: str, key: str, used: int, expected: int) -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    sensor = next(s for s in sensors if s.unique_id == f"abc_{suffix}")
    raw = encode({"consumable": {"duration": {key: used}}})
    vacuum = type("Vacuum", (), {"tuyastatus": {"116": raw}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.native_value == expected
    assert sensor.extra_state_attributes == {
        "life_hours": {"FM": 200, "RB": 250, "SB": 250, "SS": 35}[key]
    }


async def test_keeps_last_value_until_vacuum_reports() -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    sensor = next(s for s in sensors if s.unique_id == "abc_filter_remaining")
    vacuum = type("Vacuum", (), {"tuyastatus": None})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    with patch.object(
        sensor,
        "async_get_last_sensor_data",
        AsyncMock(return_value=SensorExtraStoredData(182, "h")),
    ):
        await sensor.async_added_to_hass()
    await sensor.async_update()

    assert sensor.available
    assert sensor.native_value == 182

    vacuum.tuyastatus = {"116": encode({"consumable": {"duration": {"FM": 20}}})}
    await sensor.async_update()

    assert sensor.native_value == 180


async def test_plain_datapoint() -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    sensor = next(s for s in sensors if s.unique_id == "abc_dps_122")
    vacuum = type("Vacuum", (), {"tuyastatus": {"122": "Continue"}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.native_value == "Continue"
    assert not sensor.entity_registry_enabled_default


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Recharge", "Returning to Dock"), ("Sleeping", "Sleeping")],
)
async def test_status_sensor(raw: str, expected: str) -> None:
    sensors = json_sensors({"id": "abc", "name": "Vac"}, ROBOVAC_MODELS["T2182"])
    sensor = next(s for s in sensors if s.unique_id == "abc_status")
    vacuum = type("Vacuum", (), {"tuyastatus": {"15": raw}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.native_value == expected


@pytest.mark.parametrize(
    ("suffix", "dps", "data", "expected"),
    [
        ("auto_uvc", "112", {"value": [{"mode": "autoUVC", "level": "OFF"}]}, False),
        ("multi_maps", "117", {"MultiMaps": "ON"}, True),
        ("ui_led", "113", {"value": [{"mode": "UILED", "switch": True}]}, True),
        ("child_lock", "113", {"value": []}, None),
    ],
)
async def test_binary_sensors(
    suffix: str, dps: str, data: Any, expected: bool | None
) -> None:
    spec = next(
        s for s in ROBOVAC_MODELS["T2182"].json_binary_sensors if s.suffix == suffix
    )
    sensor = RobovacJsonBinarySensor({"id": "abc", "name": "Vac"}, spec)
    vacuum = type("Vacuum", (), {"tuyastatus": {dps: encode(data)}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.is_on is expected


@pytest.mark.parametrize(
    ("speed", "icon"), [("Quiet", "mdi:fan-speed-1"), ("Max", "mdi:fan-plus")]
)
async def test_fan_speed_icon(speed: str, icon: str) -> None:
    select = RobovacFanSpeedSelect({"id": "abc", "name": "Vac", "model": "T2182"})
    vacuum = type(
        "Vacuum",
        (),
        {"vacuum": object(), "fan_speed": speed, "fan_speed_list": select.options},
    )()
    select.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await select.async_update()

    assert select.icon == icon


@pytest.mark.parametrize(
    ("level", "icon"), [("Dry", "mdi:water-off"), ("High", "mdi:water-plus")]
)
async def test_water_level_icon(level: str, icon: str) -> None:
    item = {"id": "abc", "name": "Vac"}
    sensor = next(
        s for s in json_sensors(item, ROBOVAC_MODELS["T2182"])
        if s.unique_id == "abc_water_mode"
    )
    raw = base64.b64encode(
        json.dumps({"value": [{"mode": "waterMode", "level": level}]}).encode()
    ).decode()
    vacuum = type("Vacuum", (), {"tuyastatus": {"112": raw}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.icon == icon


@pytest.mark.parametrize(
    ("switch", "unlocked"), [(True, False), (False, True)]
)
async def test_child_lock_state(switch: bool, unlocked: bool) -> None:
    spec = next(
        s for s in ROBOVAC_MODELS["T2182"].json_binary_sensors
        if s.suffix == "child_lock"
    )
    sensor = RobovacJsonBinarySensor({"id": "abc", "name": "Vac"}, spec)
    raw = encode({"value": [{"mode": "childSwitch", "switch": switch}]})
    vacuum = type("Vacuum", (), {"tuyastatus": {"113": raw}})()
    sensor.hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": vacuum}}}})()

    await sensor.async_update()

    assert sensor.is_on is unlocked
    assert sensor.device_class == "lock"


@pytest.mark.parametrize(
    ("error_code", "icon"), [(0, None), (4, "mdi:robot-vacuum-alert")]
)
def test_vacuum_error_icon(error_code: int, icon: str | None) -> None:
    entity = RoboVacEntity.__new__(RoboVacEntity)
    entity._attr_model_code = "T2182"
    entity._attr_error_code = error_code
    entity._attr_mode = None
    entity._attr_tuya_state = "Charging"
    entity.tuyastatus = {}
    entity.vacuum = None

    assert entity.icon == icon


async def test_auto_return_switch() -> None:
    added: list[Any] = []
    entry = type(
        "Entry", (), {"data": {CONF_VACS: {"abc": {"id": "abc", "name": "Vac", "model": "T2182"}}}}
    )()

    await async_setup_entry(None, entry, added.extend)  # type: ignore[arg-type]

    assert "abc_auto_return" in [entity.unique_id for entity in added]
