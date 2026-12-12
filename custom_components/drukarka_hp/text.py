"""Pola tekstowe: opis urządzenia w drukarce (aktywne tylko przy włączonej drukarce)."""
from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import OPIS
from .entity import EncjaDrukarki


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities(OpisUrzadzenia(k, klucz) for klucz in OPIS)


class OpisUrzadzenia(EncjaDrukarki, TextEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:form-textbox"
    _attr_native_min = 0

    def __init__(self, k, klucz: str) -> None:
        nazwa, maks = OPIS[klucz]
        super().__init__(k, f"opis_{klucz}", nazwa)
        self._pole = klucz
        self._attr_native_max = maks

    @property
    def native_value(self) -> str | None:
        return self.wartosc()

    async def async_set_value(self, value: str) -> None:
        await self.coordinator.api.ustaw_opis(self._pole, value)
        await self.coordinator.odswiez_po_zmianie()
