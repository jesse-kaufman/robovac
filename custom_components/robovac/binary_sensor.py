"""On/off values packed inside base64 JSON datapoints."""
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ID, CONF_MODEL, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_VACS, DOMAIN
from .json_sensor import JsonSensor, extract
from .vacuums import ROBOVAC_MODELS, resolve_model_code


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensors for models that list them."""
    entities: list[RobovacJsonBinarySensor] = []
    for item in config_entry.data[CONF_VACS].values():
        model_class = ROBOVAC_MODELS.get(resolve_model_code(item.get(CONF_MODEL) or ""))
        entities.extend(
            RobovacJsonBinarySensor(item, spec)
            for spec in getattr(model_class, "json_binary_sensors", ())
        )
    async_add_entities(entities)


class RobovacJsonBinarySensor(BinarySensorEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(self, item: dict[str, Any], spec: JsonSensor) -> None:
        self.robovac_id = item[CONF_ID]
        self._dps = spec.dps
        self._path = spec.path
        self._lock = spec.lock
        if spec.lock:
            self._attr_device_class = BinarySensorDeviceClass.LOCK
        self._attr_unique_id = f"{item[CONF_ID]}_{spec.suffix}"
        self._attr_name = spec.name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, item[CONF_ID])}, name=item[CONF_NAME]
        )

    async def async_added_to_hass(self) -> None:
        """Show the last saved value until the vacuum reports a new one."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in ("on", "off"):
            self._attr_is_on = last.state == "on"
            self._attr_available = True

    async def async_update(self) -> None:
        vacuum = self.hass.data[DOMAIN][CONF_VACS].get(self.robovac_id)
        raw = (vacuum.tuyastatus or {}).get(self._dps) if vacuum else None
        if not raw:
            # Nothing received yet: keep what is shown now
            self._attr_available = self._attr_is_on is not None
            return
        value = str(extract(raw, self._path)).lower()
        is_on = {"on": True, "off": False}.get(value)
        # For Home Assistant's lock class, on means unlocked
        if self._lock and is_on is not None:
            is_on = not is_on
        self._attr_is_on = is_on
        self._attr_available = self._attr_is_on is not None
