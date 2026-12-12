"""Drukarka HP – odczyt (LEDM) i sterowanie (panel WWW drukarki)."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DrukarkaHP
from .const import CONF_HOST, PLATFORMS
from .coordinator import KoordynatorDrukarki


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = DrukarkaHP(async_get_clientsession(hass), entry.data[CONF_HOST])
    koordynator = KoordynatorDrukarki(hass, entry, api)
    # pierwszy odczyt bez wymogu, by drukarka była włączona: encje powstają zawsze,
    # więc odpytywanie trwa i drukarka zostanie wykryta zaraz po włączeniu
    await koordynator.async_refresh()
    entry.runtime_data = koordynator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
