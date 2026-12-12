# Drukarka HP – integracja Home Assistant

Integracja dla drukarek HP z interfejsem LEDM i panelem WWW (sprawdzona na HP LaserJet Pro MFP M125nw).

## Co robi

- **Online / offline** – czujnik połączenia.
- **Czujniki pamiętają ostatnie wartości** – gdy drukarka jest wyłączona i po restarcie Home Assistant.
- **Sterowanie działa tylko przy włączonej drukarce** (przy wyłączonej jest niedostępne).
- Drukarka jest wykrywana sama po włączeniu – nie trzeba przeładowywać integracji.

### Czujniki
Stan (po polsku), toner (% i dane wkładu w atrybutach), pozostało stron, wydrukowano na wkładzie, stan tonera,
wydruki razem, wydruki ekonomiczne, kopie, skany, zacięcia, nieudane pobrania kartki, poprzedni toner,
dziennik zdarzeń, wolna pamięć, problem.

### Sterowanie
- Uśpienie po: 5 / 15 / 30 / 60 min
- Automatyczne wyłączenie po: nigdy / 2 / 4 / 8 godz.
- Zdarzenia budzące: przycisk, zadanie USB, zadanie z sieci LAN, zadanie przez Wi-Fi
- Wydruk: raport konfiguracji, stan materiałów, strona wykorzystania, strona demonstracyjna
- Opis urządzenia: nazwa, lokalizacja, firma, osoba kontaktowa, numer inwentarzowy

## Jak działa
- Odczyt: pliki `/DevMgmt/*Dyn.xml` (LEDM) co 30 s.
- Zapis: te same formularze, które wysyła panel WWW drukarki (`/SSI/...`).

## Instalacja
Marketplace → Dodaj z linku → `https://github.com/casper255/ha-drukarka-hp`, potem restart HA
i Ustawienia → Urządzenia i usługi → Dodaj integrację → „Drukarka HP” (drukarka musi być włączona tylko przy dodawaniu).
