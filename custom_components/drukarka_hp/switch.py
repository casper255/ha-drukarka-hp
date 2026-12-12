"""Przełączniki: zdarzenia budzące drukarkę (aktywne tylko przy włączonej drukarce)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import BUDZENIE
from .entity import EncjaDrukarki


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities(Budzenie(k, klucz) for klucz in BUDZENIE)


class Budzenie(EncjaDrukarki, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:alarm"

    def __init__(self, k, klucz: str) -> None:
        super().__init__(k, f"budzenie_{klucz}", BUDZENIE[klucz][1])
        self._zdarzenie = klucz

    def _wlaczone(self) -> list[str]:
        ledm = set(self.wartosc("budzenie") or [])
        return [k for k, (v, _) in BUDZENIE.items() if v in ledm]

    @property
    def is_on(self) -> bool | None:
        if "budzenie" not in (self.coordinator.data or {}):
            return None
        return self._zdarzenie in self._wlaczone()

    async def _ustaw(self, wlacz: bool) -> None:
        nowe = set(self._wlaczone())
        if wlacz:
            nowe.add(self._zdarzenie)
        else:
            nowe.discard(self._zdarzenie)
        await self.coordinator.api.ustaw_energie(budzenie=[k for k in BUDZENIE if k in nowe])
        await self.coordinator.odswiez_po_zmianie()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._ustaw(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._ustaw(False)
