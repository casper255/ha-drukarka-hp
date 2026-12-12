"""Klient drukarki HP z interfejsem LEDM (odczyt) i wbudowanym panelem WWW (zapis).

Odczyt: pliki XML /DevMgmt/*Dyn.xml (te same, które czyta panel drukarki).
Zapis: formularze HTML panelu drukarki (/SSI/...), wysyłane dokładnie tak,
jak robi to przeglądarka: najpierw pobierana jest strona z formularzem,
z niej brane są wszystkie pola z bieżącymi wartościami, podmieniane są tylko
zmieniane pola i całość jest wysyłana metodą POST pod adres z atrybutu action.
"""
from __future__ import annotations

import asyncio
import logging
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=10)

EP_STATUS = "/DevMgmt/ProductStatusDyn.xml"
EP_CONSUMABLE = "/DevMgmt/ConsumableConfigDyn.xml"
EP_USAGE = "/DevMgmt/ProductUsageDyn.xml"
EP_CONFIG = "/DevMgmt/ProductConfigDyn.xml"
EP_LOGS = "/DevMgmt/ProductLogsDyn.xml"

PAGE_ECO = "/SSI/Auth/set_config_ecosmart.htm"
PAGE_PAGES = "/SSI/info_internalPages.htm"
PAGE_INFO = "/SSI/Auth/set_config_deviceinfo.htm"

# pola formularzy (nazwy z kodu panelu drukarki)
F_SLEEP = "ID 34080513"          # uśpienie po: 300/900/1800/3600 s
F_AUTOOFF = "ID 34080769"        # automatyczne wyłączenie po: 0/120/240/480 min
F_WAKE = "ID_b 34081025"         # zdarzenia budzące (checkboxy, wartości 8/1/2/4)
WAKE_VALUES = {"przycisk": "8", "usb": "1", "lan": "2", "wifi": "4"}
F_PAGE = "ID 33628928"           # wydruk strony: .1 konfiguracja, .2 materiały, .3 wykorzystanie, .4 demo
INFO_FIELDS = {
    "nazwa": "ID 34083072",
    "nr_inwentarzowy": "ID 34082304",
    "firma": "ID 34082560",
    "kontakt": "ID 34082816",
    "lokalizacja": "ID 34083328",
}


class DrukarkaNiedostepna(Exception):
    """Drukarka nie odpowiada (wyłączona albo poza siecią)."""


def _bez_ns(tag: str) -> str:
    return re.sub(r"^\{[^}]*\}", "", tag)


def _znajdz(el: ET.Element | None, *sciezka: str) -> ET.Element | None:
    """Szuka elementu po kolejnych nazwach (bez przestrzeni nazw)."""
    for nazwa in sciezka:
        if el is None:
            return None
        el = next((c for c in el if _bez_ns(c.tag) == nazwa), None)
    return el


def _tekst(el: ET.Element | None, *sciezka: str) -> str | None:
    e = _znajdz(el, *sciezka)
    if e is None or e.text is None:
        return None
    return e.text.strip()


def _int(v: str | None) -> int | None:
    try:
        return int(v) if v is not None else None
    except ValueError:
        return None


class _Formularze(HTMLParser):
    """Zbiera formularze strony: action i pola (input/select) z bieżącymi wartościami."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.formularze: list[dict[str, Any]] = []
        self._f: dict[str, Any] | None = None
        self._select: str | None = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        tag = tag.lower()
        if tag == "form":
            self._f = {"action": a.get("action", ""), "pola": [], "przyciski": []}
            self.formularze.append(self._f)
            return
        if self._f is None:
            return
        if tag == "input":
            typ = a.get("type", "text").lower()
            nazwa = a.get("name")
            if not nazwa:
                return
            if typ == "submit":
                self._f["przyciski"].append((nazwa, a.get("value", "")))
            elif typ == "checkbox":
                if "checked" in a:
                    self._f["pola"].append((nazwa, a.get("value", "on")))
            elif typ in ("text", "hidden", "password"):
                self._f["pola"].append((nazwa, a.get("value", "")))
        elif tag == "select":
            self._select = a.get("name")
            self._f["pola"].append((self._select, None))
        elif tag == "option" and self._select:
            if "selected" in a:
                pola = self._f["pola"]
                for i in range(len(pola) - 1, -1, -1):
                    if pola[i][0] == self._select:
                        pola[i] = (self._select, a.get("value", ""))
                        break

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "select":
            self._select = None
        elif tag == "form":
            self._f = None


class DrukarkaHP:
    """Odczyt i sterowanie drukarką HP po sieci."""

    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        self._s = session
        self._base = f"http://{host}"
        self._zapis = asyncio.Lock()

    # ---------- odczyt ----------
    async def _get(self, sciezka: str) -> str:
        try:
            async with self._s.get(self._base + sciezka, timeout=TIMEOUT) as r:
                if r.status != 200:
                    raise DrukarkaNiedostepna(f"{sciezka}: HTTP {r.status}")
                return await r.text(errors="ignore")
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
            raise DrukarkaNiedostepna(f"{sciezka}: {e}") from e

    async def _xml(self, sciezka: str) -> ET.Element:
        tekst = await self._get(sciezka)
        try:
            return ET.fromstring(tekst.encode("utf-8"))
        except ET.ParseError as e:
            raise DrukarkaNiedostepna(f"{sciezka}: zły XML ({e})") from e

    async def informacje(self) -> dict[str, Any]:
        """Model, numer seryjny, UUID – do konfiguracji integracji."""
        r = await self._xml(EP_CONFIG)
        pi = _znajdz(r, "ProductInformation")
        return {
            "model": _tekst(pi, "MakeAndModel"),
            "serial": _tekst(pi, "SerialNumber"),
            "uuid": _tekst(pi, "UUID"),
            "numer_produktu": _tekst(pi, "ProductNumber"),
        }

    async def odczytaj(self) -> dict[str, Any]:
        """Pełny odczyt. Rzuca DrukarkaNiedostepna, gdy drukarka nie odpowiada."""
        status = await self._xml(EP_STATUS)
        cons, usage, conf, logs = await asyncio.gather(
            self._xml(EP_CONSUMABLE), self._xml(EP_USAGE), self._xml(EP_CONFIG), self._xml(EP_LOGS)
        )
        info_html = await self._get(PAGE_INFO)
        d: dict[str, Any] = {}

        # stan
        d["stan"] = _tekst(status, "Status", "StatusCategory")
        alerty = []
        tab = _znajdz(status, "AlertTable")
        if tab is not None:
            for al in tab:
                if _bez_ns(al.tag) == "Alert":
                    alerty.append(_tekst(al, "ProductStatusAlertID"))
        d["alerty"] = [a for a in alerty if a]

        # toner
        ci = _znajdz(cons, "ConsumableInfo")
        d["toner_procent"] = _int(_tekst(ci, "ConsumablePercentageLevelRemaining"))
        d["toner_stan"] = _tekst(ci, "ConsumableLifeState", "ConsumableState")
        d["toner_marka"] = _tekst(ci, "ConsumableLifeState", "Brand")
        d["toner_numer"] = _tekst(ci, "ProductNumber")
        d["toner_producent"] = _tekst(ci, "Manufacturer", "Name")
        d["toner_data_produkcji"] = _tekst(ci, "Manufacturer", "Date")
        d["toner_data_instalacji"] = _tekst(ci, "Installation", "Date")
        d["toner_numer_seryjny"] = _tekst(ci, "SerialNumber")
        d["toner_wydajnosc"] = _int(_tekst(ci, "ConsumableEstimatedPages", "ValueInt"))
        d["toner_prog_niski"] = _int(_tekst(ci, "ConsumableLowThreshold"))

        # liczniki
        pu = _znajdz(usage, "PrinterSubunit")
        d["wydruki"] = _int(_tekst(pu, "TotalImpressions"))
        d["wydruki_ekonomiczne"] = _int(_tekst(pu, "DraftImpressions"))
        d["zaciecia"] = _int(_tekst(pu, "JamEvents"))
        d["nieudane_pobrania"] = _int(_tekst(pu, "MispickEvents"))
        cu = _znajdz(usage, "ConsumableSubunit", "Consumable")
        d["toner_wydrukowano"] = _int(_tekst(cu, "TotalImpressions"))
        d["toner_pozostalo_stron"] = _int(_tekst(cu, "EstimatedPagesRemaining"))
        d["poprzedni_toner_wydrukowano"] = _int(_tekst(cu, "PreviousCartridgeData", "TotalImpressions"))
        d["poprzedni_toner_procent"] = _int(
            _tekst(cu, "PreviousCartridgeData", "ConsumableRawPercentageLevelRemaining")
        )
        d["poprzedni_toner_data_instalacji"] = _tekst(cu, "PreviousCartridgeData", "Installation", "Date")
        d["skany"] = _int(_tekst(_znajdz(usage, "ScannerEngineSubunit"), "FlatbedImages"))
        d["kopie"] = _int(_tekst(_znajdz(usage, "CopyApplicationSubunit"), "TotalImpressions"))

        # ustawienia energii (bieżące wartości z ProductConfigDyn)
        ps = _znajdz(conf, "ProductSettings")
        d["uspienie"] = _tekst(ps, "PowerSaveTimeout")
        aoao = _znajdz(ps, "AutoOffAutoOn", "AutoOffDelay")
        d["autowylaczenie"] = _tekst(aoao, "AutoOffDelayTime") if _tekst(aoao, "AutoOffDelaySetting") == "enabled" else "never"
        zdarzenia = set()
        ev = _znajdz(aoao, "AutoOnEvents")
        if ev is not None:
            for e in ev:
                if e.text:
                    zdarzenia.add(e.text.strip())
        d["budzenie"] = sorted(zdarzenia)
        mem = _znajdz(conf, "Memory")
        d["pamiec_wolna"] = _int(_tekst(mem, "AvailableMemory"))
        d["pamiec_calkowita"] = _int(_tekst(mem, "TotalMemory"))

        # dziennik zdarzeń
        zd = []
        el = _znajdz(logs, "EventLog")
        if el is not None:
            for e in el:
                if _bez_ns(e.tag) == "Event":
                    zd.append(
                        {
                            "nr": _int(_tekst(e, "SequenceNumber")),
                            "kod": _tekst(e, "EventCode"),
                            "strony": _int(_tekst(e, "TotalImpressions")),
                        }
                    )
        # najnowsze na górze: drukarka numeruje od najnowszego (nr 1 = najwięcej stron)
        zd.sort(key=lambda x: x["strony"] or 0, reverse=True)
        d["dziennik"] = zd

        # opis urządzenia (z formularza panelu)
        f = self._formularz(info_html, "set_config_deviceinfo")
        pola = dict(f["pola"]) if f else {}
        for klucz, pole in INFO_FIELDS.items():
            d["opis_" + klucz] = pola.get(pole)
        return d

    # ---------- zapis (formularze panelu) ----------
    @staticmethod
    def _formularz(html: str, fragment_action: str) -> dict[str, Any] | None:
        p = _Formularze()
        p.feed(html)
        return next((f for f in p.formularze if fragment_action in f["action"]), None)

    async def _wyslij(self, strona: str, fragment_action: str, zmiany: dict[str, Any], przycisk: str) -> None:
        """Pobiera stronę, bierze pola formularza z bieżącymi wartościami, podmienia zmiany i wysyła."""
        async with self._zapis:
            html = await self._get(strona)
            f = self._formularz(html, fragment_action)
            if f is None:
                raise DrukarkaNiedostepna(f"brak formularza {fragment_action} na {strona}")
            pola = [(n, v) for n, v in f["pola"] if v is not None]
            for nazwa, wartosc in zmiany.items():
                pola = [(n, v) for n, v in pola if n != nazwa]
                if isinstance(wartosc, (list, tuple)):
                    pola.extend((nazwa, str(x)) for x in wartosc)
                else:
                    pola.append((nazwa, str(wartosc)))
            btn = next(((n, v) for n, v in f["przyciski"] if n == przycisk), None)
            if btn is None:
                raise DrukarkaNiedostepna(f"brak przycisku {przycisk} w formularzu {fragment_action}")
            pola.append(btn)
            url = f["action"] if f["action"].startswith("/") else "/SSI/" + f["action"]
            try:
                async with self._s.post(
                    self._base + url,
                    data=pola,
                    timeout=TIMEOUT,
                    headers={"Referer": self._base + strona},
                ) as r:
                    await r.read()
                    if r.status != 200:
                        raise DrukarkaNiedostepna(f"zapis {url}: HTTP {r.status}")
            except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
                raise DrukarkaNiedostepna(f"zapis {url}: {e}") from e

    async def ustaw_energie(
        self, uspienie_s: int | None = None, autowylaczenie_min: int | None = None, budzenie: list[str] | None = None
    ) -> None:
        zmiany: dict[str, Any] = {}
        if uspienie_s is not None:
            zmiany[F_SLEEP] = uspienie_s
        if autowylaczenie_min is not None:
            zmiany[F_AUTOOFF] = autowylaczenie_min
        if budzenie is not None:
            zmiany[F_WAKE] = [WAKE_VALUES[b] for b in budzenie]
        await self._wyslij(PAGE_ECO, "config_ecosmart_result", zmiany, "Apply")

    async def drukuj_strone(self, nr: int) -> None:
        await self._wyslij(PAGE_PAGES, "internalPages_result", {}, f"{F_PAGE}.{nr}")

    async def ustaw_opis(self, klucz: str, wartosc: str) -> None:
        await self._wyslij(PAGE_INFO, "set_config_deviceinfo", {INFO_FIELDS[klucz]: wartosc}, "Apply")

    async def formularz_energii(self) -> list[tuple[str, str]]:
        """Pola formularza energii z bieżącymi wartościami (do testu, bez wysyłania)."""
        f = self._formularz(await self._get(PAGE_ECO), "config_ecosmart_result")
        return [(n, v) for n, v in (f["pola"] if f else []) if v is not None]
