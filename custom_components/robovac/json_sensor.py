"""Sensors for values packed inside base64 JSON datapoints."""
import base64
import json
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import CONF_ID, CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_VACS, DOMAIN


def extract(raw: str, path: tuple[str, ...]) -> Any:
    """Decode one datapoint and walk path. "key=x" picks a list item."""
    try:
        data = json.loads(base64.b64decode(raw))
        for step in path:
            if "=" in step:
                key, want = step.split("=", 1)
                data = next(x for x in data if x.get(key) == want)
            else:
                data = data[step]
    except (ValueError, TypeError, KeyError, StopIteration, AttributeError):
        return None
    if isinstance(data, bool):
        return "on" if data else "off"
    if isinstance(data, float):
        return round(data, 2)
    return data


class RobovacJsonSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(
        self,
        item: dict[str, Any],
        suffix: str,
        name: str,
        dps: str,
        path: tuple[str, ...],
        unit: str | None,
        names: dict[str, str] | None = None,
    ) -> None:
        self.robovac_id = item[CONF_ID]
        self._dps = dps
        self._path = path
        self._names = names or {}
        self._attr_unique_id = f"{item[CONF_ID]}_{suffix}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, item[CONF_ID])}, name=item[CONF_NAME]
        )

    async def async_update(self) -> None:
        vacuum = self.hass.data[DOMAIN][CONF_VACS].get(self.robovac_id)
        raw = (vacuum.tuyastatus or {}).get(self._dps) if vacuum else None
        value = extract(raw, self._path) if raw else None
        self._attr_available = value is not None
        self._attr_native_value = (
            self._names.get(value, value) if isinstance(value, str) else value
        )


def json_sensors(item: dict[str, Any], model_class: type) -> list[RobovacJsonSensor]:
    return [
        RobovacJsonSensor(item, *spec)
        for spec in getattr(model_class, "json_sensors", ())
    ]
