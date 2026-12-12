"""Wybór: uśpienie i automatyczne wyłączenie (aktywne tylko przy włączonej drukarce)."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import AUTOWYLACZENIE, USPIENIE
from .entity import EncjaDrukarki


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities([
        WyborEnergii(k, "uspienie", "Uśpienie po", "mdi:sleep", USPIENIE, "uspienie_s"),
        WyborEnergii(k, "autowylaczenie", "Automatyczne wyłączenie po", "mdi:power-sleep", AUTOWYLACZENIE, "autowylaczenie_min"),
    ])


class WyborEnergii(EncjaDrukarki, SelectEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, k, klucz, nazwa, ikona, mapa: dict, parametr: str) -> None:
        super().__init__(k, klucz, nazwa)
        self._attr_icon = ikona
        self._mapa = mapa
        self._parametr = parametr
        self._attr_options = [etykieta for _, etykieta in mapa.values()]

    @property
    def current_option(self) -> str | None:
        v = self.wartosc()
        return self._mapa[v][1] if v in self._mapa else None

    async def async_select_option(self, option: str) -> None:
        wartosc = next(liczba for liczba, etykieta in self._mapa.values() if etykieta == option)
        await self.coordinator.api.ustaw_energie(**{self._parametr: wartosc})
        await self.coordinator.odswiez_po_zmianie()
