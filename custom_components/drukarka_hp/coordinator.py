"""Koordynator: odpytuje drukarkę; gdy nie odpowiada – zostawia ostatnie dane i zgłasza offline."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import DrukarkaHP, DrukarkaNiedostepna
from .const import DOMAIN, INTERWAL_ONLINE

_LOGGER = logging.getLogger(__name__)


class KoordynatorDrukarki(DataUpdateCoordinator[dict[str, Any]]):
    """Dane: {'online': bool, ...ostatni pełny odczyt...}.

    Nigdy nie zgłasza błędu aktualizacji – wyłączona drukarka to zwykły stan
    (online=False), a encje pokazują ostatnie znane wartości.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DrukarkaHP) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=INTERWAL_ONLINE,
        )
        self.api = api
        self._ostatnie: dict[str, Any] = {}

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            d = await self.api.odczytaj()
        except DrukarkaNiedostepna as e:
            if self._ostatnie.get("online", True):
                _LOGGER.info("Drukarka nie odpowiada (%s) – pokazuję ostatnie dane", e)
            self._ostatnie = {**self._ostatnie, "online": False}
            return self._ostatnie
        if not self._ostatnie.get("online"):
            _LOGGER.info("Drukarka odpowiada")
        self._ostatnie = {**d, "online": True}
        return self._ostatnie

    async def odswiez_po_zmianie(self) -> None:
        await self.async_request_refresh()
