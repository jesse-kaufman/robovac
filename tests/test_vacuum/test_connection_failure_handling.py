"""A single failed connection must not show as an error."""
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.robovac.const import CONF_VACS, DOMAIN
from custom_components.robovac.sensor import RobovacErrorSensor
from custom_components.robovac.vacuum import RoboVacEntity


def sensor_for(entity: Any) -> RobovacErrorSensor:
    sensor = RobovacErrorSensor({"id": "abc", "name": "Vac"}, "106")
    hass = type("Hass", (), {"data": {DOMAIN: {CONF_VACS: {"abc": entity}}}})()
    sensor.hass = hass
    return sensor


@pytest.mark.parametrize(
    ("error_code", "status", "expected"),
    [
        (0, {"106": "CONNECTION_FAILED"}, "No error"),
        ("CONNECTION_FAILED", {}, "CONNECTION_FAILED"),
        (4, {"106": 4}, 4),
        (0, {"106": 0}, 0),
    ],
)
async def test_error_sensor_value(error_code: Any, status: dict, expected: Any) -> None:
    vacuum = type(
        "Decoder", (), {"getRoboVacHumanReadableValue": lambda self, c, v: v}
    )()
    entity = type(
        "Entity",
        (),
        {"error_code": error_code, "tuyastatus": status, "vacuum": vacuum},
    )()
    sensor = sensor_for(entity)

    await sensor.async_update()

    assert sensor.native_value == expected


async def test_updates_without_a_connection_count_as_failures(
    mock_robovac: Any, mock_vacuum_data: Any
) -> None:
    """During backoff async_get returns without reaching the vacuum."""
    with patch(
        "custom_components.robovac.vacuum.RoboVac", return_value=mock_robovac
    ):
        entity = RoboVacEntity(mock_vacuum_data)
    entity.vacuum.async_get = AsyncMock()
    code = entity.get_dps_code("ERROR_CODE")
    entity.vacuum._dps = {code: "CONNECTION_FAILED"}

    for _ in range(2):
        await entity.async_update()
    assert entity.available

    await entity.async_update()
    assert not entity.available
    assert entity.error_code == "CONNECTION_FAILED"

    entity.vacuum._dps = {code: 0}
    await entity.async_update()
    assert entity.available
    assert entity.error_code != "CONNECTION_FAILED"
