"""Wspólna klasa encji."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import KoordynatorDrukarki


class EncjaDrukarki(CoordinatorEntity[KoordynatorDrukarki]):
    _attr_has_entity_name = True
    # sterowanie działa tylko przy włączonej drukarce; czujniki nadpisują to w sensor.py
    wymaga_online = True

    def __init__(self, koordynator: KoordynatorDrukarki, klucz: str, nazwa: str) -> None:
        super().__init__(koordynator)
        entry = koordynator.config_entry
        self._klucz = klucz
        self._attr_name = nazwa
        self._attr_unique_id = f"{entry.unique_id}_{klucz}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            manufacturer="HP",
            model=entry.data.get("model"),
            serial_number=entry.data.get("serial"),
            name=entry.title,
            configuration_url=f"http://{entry.data['host']}/",
        )

    @property
    def online(self) -> bool:
        return bool((self.coordinator.data or {}).get("online"))

    @property
    def available(self) -> bool:
        if self.wymaga_online:
            return self.online
        return True

    def wartosc(self, klucz: str | None = None):
        return (self.coordinator.data or {}).get(klucz or self._klucz)
