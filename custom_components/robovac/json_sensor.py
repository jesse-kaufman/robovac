"""Sensors for base64 JSON datapoints and unnamed plain ones."""
import base64
import json
from typing import Any, NamedTuple

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import CONF_ID, CONF_NAME, EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_VACS, DOMAIN


class JsonSensor(NamedTuple):
    """One sensor read from a datapoint. An empty path means a plain value."""

    suffix: str
    name: str
    dps: str
    path: tuple[str, ...]
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    diagnostic: bool = False
    value_names: dict[str, str] | None = None
    options: tuple[str, ...] | None = None
    # Service life in hours; the sensor then shows the hours remaining
    life_hours: int | None = None
    # False adds the sensor to Home Assistant switched off
    enabled_default: bool = True
    # Icon for each shown value
    icons: dict[str, str] | None = None
    # Binary sensor shown as a lock: "on" in the data means locked
    lock: bool = False
    # Fixed icon
    icon: str | None = None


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


class RobovacJsonSensor(RestoreSensor):
    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(self, item: dict[str, Any], spec: JsonSensor) -> None:
        self.robovac_id = item[CONF_ID]
        self._dps = spec.dps
        self._path = spec.path
        self._names = spec.value_names or {}
        self._life_hours = spec.life_hours
        self._icons = spec.icons or {}
        if spec.icon:
            self._attr_icon = spec.icon
        self._attr_entity_registry_enabled_default = spec.enabled_default
        if spec.life_hours is not None:
            self._attr_extra_state_attributes = {"life_hours": spec.life_hours}
        if spec.options:
            self._attr_options = list(spec.options)
        self._attr_unique_id = f"{item[CONF_ID]}_{spec.suffix}"
        self._attr_name = spec.name
        self._attr_native_unit_of_measurement = spec.unit
        self._attr_device_class = spec.device_class
        self._attr_state_class = spec.state_class
        if spec.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, item[CONF_ID])}, name=item[CONF_NAME]
        )

    async def async_added_to_hass(self) -> None:
        """Show the last saved value until the vacuum reports a new one."""
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        if last is not None and last.native_value is not None:
            self._attr_native_value = last.native_value
            self._attr_available = True
            self._set_icon()

    def _set_icon(self) -> None:
        if self._icons:
            self._attr_icon = self._icons.get(str(self._attr_native_value))

    async def async_update(self) -> None:
        vacuum = self.hass.data[DOMAIN][CONF_VACS].get(self.robovac_id)
        raw = (vacuum.tuyastatus or {}).get(self._dps) if vacuum else None
        if not raw:
            # Nothing received yet: keep what is shown now
            self._attr_available = self._attr_native_value is not None
            return
        value = extract(raw, self._path) if self._path else str(raw)
        if isinstance(value, str):
            value = self._names.get(value, value)
        if self._life_hours is not None:
            value = (
                max(self._life_hours - value, 0) if isinstance(value, int) else None
            )
        self._attr_available = value is not None
        # Home Assistant rejects a value that is not in the list of options
        if self._attr_device_class == SensorDeviceClass.ENUM:
            value = value if value in (self._attr_options or []) else None
        self._attr_native_value = value
        self._set_icon()


def json_sensors(item: dict[str, Any], model_class: type) -> list[RobovacJsonSensor]:
    return [
        RobovacJsonSensor(item, spec)
        for spec in getattr(model_class, "json_sensors", ())
    ]
