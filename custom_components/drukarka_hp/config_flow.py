"""Dodanie drukarki: adres IP; drukarka musi być włączona tylko przy dodawaniu."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DrukarkaHP, DrukarkaNiedostepna
from .const import CONF_HOST, DOMAIN


class DrukarkaHPFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        bledy: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                info = await DrukarkaHP(async_get_clientsession(self.hass), host).informacje()
            except DrukarkaNiedostepna:
                bledy["base"] = "brak_polaczenia"
            else:
                if not info.get("serial"):
                    bledy["base"] = "nie_hp"
                else:
                    await self.async_set_unique_id(info["serial"])
                    self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                    return self.async_create_entry(
                        title=info.get("model") or "Drukarka HP",
                        data={CONF_HOST: host, "model": info.get("model"), "serial": info["serial"]},
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str}),
            errors=bledy,
        )
