"""Przyciski: wydruk stron informacyjnych (aktywne tylko przy włączonej drukarce)."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STRONY
from .entity import EncjaDrukarki


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities(WydrukStrony(k, nr, nazwa) for nr, nazwa in STRONY.items())


class WydrukStrony(EncjaDrukarki, ButtonEntity):
    _attr_icon = "mdi:printer-outline"

    def __init__(self, k, nr: int, nazwa: str) -> None:
        super().__init__(k, f"strona_{nr}", nazwa)
        self._nr = nr

    async def async_press(self) -> None:
        await self.coordinator.api.drukuj_strone(self._nr)
        await self.coordinator.odswiez_po_zmianie()
