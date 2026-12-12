"""Czujniki dwustanowe: online/offline i problem."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import EncjaDrukarki

# stany drukarki, które nie są problemem
STANY_OK = {"ready", "processing", "inPowerSave", "initializing", "coolDownMode", "scanProcessing", "cancelJob"}


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities([Online(k), Problem(k)])


class Online(EncjaDrukarki, BinarySensorEntity):
    wymaga_online = False
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_icon = "mdi:printer-check"

    def __init__(self, k) -> None:
        super().__init__(k, "online", "Online")

    @property
    def is_on(self) -> bool:
        return self.online


class Problem(EncjaDrukarki, BinarySensorEntity, RestoreEntity):
    wymaga_online = False
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, k) -> None:
        super().__init__(k, "problem", "Problem")
        self._przywrocony: bool | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        s = await self.async_get_last_state()
        if s is not None and s.state in ("on", "off"):
            self._przywrocony = s.state == "on"

    @property
    def is_on(self) -> bool | None:
        d = self.coordinator.data or {}
        if "wydruki" not in d:
            return self._przywrocony
        return bool(d.get("alerty")) or (d.get("stan") not in STANY_OK) or (d.get("toner_stan") not in (None, "ok"))

    @property
    def extra_state_attributes(self):
        d = self.coordinator.data or {}
        if "wydruki" not in d:
            return None
        return {"stan": d.get("stan"), "toner": d.get("toner_stan"), "alerty": d.get("alerty") or []}
