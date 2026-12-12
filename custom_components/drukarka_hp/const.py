"""Stałe integracji Drukarka HP."""
from datetime import timedelta

DOMAIN = "drukarka_hp"
CONF_HOST = "host"

INTERWAL_ONLINE = timedelta(seconds=30)   # odczyt, gdy drukarka odpowiada
PLATFORMS = ["binary_sensor", "sensor", "select", "switch", "button", "text"]

# stany drukarki (StatusCategory z ProductStatusCap tej drukarki) -> polska nazwa
STANY = {
    "ready": "gotowa",
    "cancelJob": "anulowanie zadania",
    "initializing": "uruchamianie",
    "processing": "drukuje",
    "coolDownMode": "chłodzenie",
    "inPowerSave": "oszczędzanie energii",
    "unknown": "nieznany",
    "manualDuplex": "ręczny druk dwustronny",
    "outputBinFull": "pełny odbiornik papieru",
    "insufficientMemory": "za mało pamięci",
    "closeDoorOrCover": "zamknij drzwiczki lub pokrywę",
    "printerMispick": "błąd pobrania kartki",
    "printerError": "błąd drukarki",
    "jamInPrinter": "zacięcie papieru",
    "manuallyFeed": "podawanie ręczne",
    "mediaPrompt": "włóż papier",
    "cartridgeMissing": "brak wkładu",
    "incompatibleConsumable": "niezgodny wkład",
    "incorrectCartridge": "nieprawidłowy wkład",
    "missingMemory": "brak pamięci",
    "defectiveMemory": "uszkodzona pamięć",
    "usedConsumable": "używany wkład",
    "replaceCartridgeOut": "wymień wkład",
    "cartridgeVeryLow": "toner bardzo niski",
    "cartridgeLow": "toner niski",
    "misprint": "błędny wydruk",
    "tonerSealInPlace": "usuń taśmę z wkładu",
    "trayEmptyOrOpen": "pusty lub otwarty podajnik",
    "nonHPSupplyDetected": "wkład innej firmy",
    "scanProcessing": "skanuje",
    "scannerError": "błąd skanera",
}
STAN_WYLACZONA = "wyłączona"

# uśpienie: wartość LEDM -> (sekundy w formularzu, etykieta)
USPIENIE = {
    "5minutes": (300, "5 min"),
    "15minutes": (900, "15 min"),
    "30minutes": (1800, "30 min"),
    "1hour": (3600, "60 min"),
}
# automatyczne wyłączenie: wartość LEDM -> (minuty w formularzu, etykieta)
AUTOWYLACZENIE = {
    "never": (0, "nigdy"),
    "2hours": (120, "2 godz."),
    "4hours": (240, "4 godz."),
    "8hours": (480, "8 godz."),
}
# zdarzenia budzące: klucz w api -> (wartość LEDM, nazwa)
BUDZENIE = {
    "przycisk": ("controlPanelTouch", "Budzenie – naciśnięcie przycisku"),
    "usb": ("usbJob", "Budzenie – zadanie USB"),
    "lan": ("ethernetJob", "Budzenie – zadanie z sieci LAN"),
    "wifi": ("wirelessJob", "Budzenie – zadanie przez Wi-Fi"),
}
# wydruki stron (numer przycisku w formularzu panelu -> nazwa)
STRONY = {
    1: "Drukuj raport konfiguracji",
    2: "Drukuj stan materiałów",
    3: "Drukuj stronę wykorzystania",
    4: "Drukuj stronę demonstracyjną",
}
OPIS = {
    "nazwa": ("Opis – nazwa urządzenia", 32),
    "lokalizacja": ("Opis – lokalizacja", 255),
    "firma": ("Opis – firma", 32),
    "kontakt": ("Opis – osoba kontaktowa", 32),
    "nr_inwentarzowy": ("Opis – numer inwentarzowy", 8),
}
