"""Czujniki – zawsze dostępne; przy wyłączonej drukarce i po restarcie HA pokazują ostatnie znane wartości."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfInformation, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STANY, STAN_WYLACZONA
from .entity import EncjaDrukarki


@dataclass(frozen=True)
class Opis:
    klucz: str
    nazwa: str
    ikona: str
    jednostka: str | None = None
    klasa: SensorDeviceClass | None = None
    stan_klasa: SensorStateClass | None = None
    kategoria: EntityCategory | None = None
    atrybuty: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _atr_toner(d: dict[str, Any]) -> dict[str, Any]:
    return {
        "numer wkładu": d.get("toner_numer"),
        "producent": d.get("toner_producent"),
        "marka": d.get("toner_marka"),
        "numer seryjny": d.get("toner_numer_seryjny"),
        "wydajność (stron)": d.get("toner_wydajnosc"),
        "próg niskiego poziomu (%)": d.get("toner_prog_niski"),
        "data produkcji": d.get("toner_data_produkcji"),
        "data instalacji": d.get("toner_data_instalacji"),
    }


def _atr_poprzedni(d: dict[str, Any]) -> dict[str, Any]:
    return {
        "pozostało przy wymianie (%)": d.get("poprzedni_toner_procent"),
        "data instalacji": d.get("poprzedni_toner_data_instalacji"),
    }


def _atr_dziennik(d: dict[str, Any]) -> dict[str, Any]:
    zd = d.get("dziennik") or []
    return {
        "strony przy zdarzeniu": zd[0]["strony"] if zd else None,
        "dziennik": [f"{z['kod']} przy {z['strony']} str." for z in zd],
    }


def _atr_stan(d: dict[str, Any]) -> dict[str, Any]:
    return {"kod": d.get("stan"), "alerty": d.get("alerty") or []}


LICZNIK = SensorStateClass.TOTAL_INCREASING
OPISY: tuple[Opis, ...] = (
    Opis("stan", "Stan", "mdi:printer", atrybuty=_atr_stan),
    Opis("toner_procent", "Toner", "mdi:printer-3d-nozzle", PERCENTAGE, None, SensorStateClass.MEASUREMENT, atrybuty=_atr_toner),
    Opis("toner_pozostalo_stron", "Toner – pozostało stron", "mdi:file-document-multiple", "str.", None, SensorStateClass.MEASUREMENT),
    Opis("toner_wydrukowano", "Toner – wydrukowano stron", "mdi:counter", "str.", None, LICZNIK),
    Opis("toner_stan", "Toner – stan", "mdi:information-outline"),
    Opis("wydruki", "Wydruki razem", "mdi:counter", "str.", None, LICZNIK),
    Opis("wydruki_ekonomiczne", "Wydruki ekonomiczne", "mdi:leaf", "str.", None, LICZNIK),
    Opis("kopie", "Kopie", "mdi:content-copy", "str.", None, LICZNIK),
    Opis("skany", "Skany z szyby", "mdi:scanner", "str.", None, LICZNIK),
    Opis("zaciecia", "Zacięcia papieru", "mdi:alert-octagon-outline", None, None, LICZNIK),
    Opis("nieudane_pobrania", "Nieudane pobrania kartki", "mdi:alert-outline", None, None, LICZNIK),
    Opis("poprzedni_toner_wydrukowano", "Poprzedni toner – wydrukowano stron", "mdi:history", "str.", None, None,
         EntityCategory.DIAGNOSTIC, _atr_poprzedni),
    Opis("ostatnie_zdarzenie", "Dziennik zdarzeń", "mdi:format-list-bulleted", None, None, None,
         EntityCategory.DIAGNOSTIC, _atr_dziennik),
    Opis("pamiec_wolna", "Wolna pamięć", "mdi:memory", UnitOfInformation.MEGABYTES, SensorDeviceClass.DATA_SIZE,
         SensorStateClass.MEASUREMENT, EntityCategory.DIAGNOSTIC),
)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    k = entry.runtime_data
    async_add_entities(CzujnikDrukarki(k, o) for o in OPISY)


class CzujnikDrukarki(EncjaDrukarki, RestoreSensor):
    wymaga_online = False

    def __init__(self, koordynator, opis: Opis) -> None:
        super().__init__(koordynator, opis.klucz, opis.nazwa)
        self._opis = opis
        self._attr_icon = opis.ikona
        self._attr_native_unit_of_measurement = opis.jednostka
        self._attr_device_class = opis.klasa
        self._attr_state_class = opis.stan_klasa
        self._attr_entity_category = opis.kategoria
        self._przywrocona: Any = None
        self._przywrocone_atr: dict[str, Any] = {}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        dane = await self.async_get_last_sensor_data()
        if dane is not None:
            self._przywrocona = dane.native_value
        stan = await self.async_get_last_state()
        if stan is not None and self._opis.atrybuty:
            self._przywrocone_atr = {k: v for k, v in stan.attributes.items() if k not in (
                "unit_of_measurement", "friendly_name", "icon", "state_class", "device_class")}
        self._aktualizuj()

    def _ma_dane(self) -> bool:
        d = self.coordinator.data or {}
        return "wydruki" in d   # był choć jeden pełny odczyt od startu HA

    def _aktualizuj(self) -> None:
        d = self.coordinator.data or {}
        k = self._opis.klucz
        if k == "stan":
            if not d.get("online"):
                self._attr_native_value = STAN_WYLACZONA
            else:
                self._attr_native_value = STANY.get(d.get("stan"), d.get("stan"))
        elif self._ma_dane():
            if k == "ostatnie_zdarzenie":
                zd = d.get("dziennik") or []
                self._attr_native_value = zd[0]["kod"] if zd else None
            else:
                self._attr_native_value = d.get(k)
        else:
            self._attr_native_value = self._przywrocona
        if self._opis.atrybuty:
            if self._ma_dane():
                self._attr_extra_state_attributes = self._opis.atrybuty(d)
            else:
                self._attr_extra_state_attributes = self._przywrocone_atr
                if k == "stan":
                    self._attr_extra_state_attributes = {"kod": None, "alerty": []}

    @callback
    def _handle_coordinator_update(self) -> None:
        self._aktualizuj()
        self.async_write_ha_state()
