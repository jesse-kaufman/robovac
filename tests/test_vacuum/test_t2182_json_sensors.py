"""Tests for T2182 (L35 Hybrid+) sensors read from base64 JSON datapoints."""
import base64
import json
from typing import Any

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory

from custom_components.robovac.const import CONF_VACS, DOMAIN
from custom_components.robovac.json_sensor import extract, json_sensors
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
    [("1", "Every clean"), ("2", "Every other clean"), ("9", "9")],
)
async def test_auto_empty_names(level: str, expected: str) -> None:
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
    assert by_id["abc_water_mode"].device_class is None
