# Laadprijzen NL: wat kost laden per kWh, per exploitant, elke dag vastgelegd

De open NDW-gegevens geven alleen de prijzen van dit moment. Deze map bewaart ze elke dag, zodat je de
prijs per exploitant over tijd kunt volgen. Bron: de tarieven en laadpunten van het
[Nationaal Dataportaal Wegverkeer](https://opendata.ndw.nu) (CC0). Deze bewerking is vrij te gebruiken
(CC0); een bronvermelding van [Tankschrift](https://tankschrift.nl/laden/) is welkom, niet verplicht.

| bestand | inhoud |
|---|---|
| `data/laatste.csv` | de laatste dag, één rij per exploitant |
| `data/geschiedenis.csv` | alle dagen sinds de start (3 december 2026) |

Kolommen: `dag`, `exploitant`, `laadpunten` (alle punten van de exploitant in de NDW-lijst),
`met_eenvoudig_tarief` (de punten waarvan de prijs van dat moment alleen uit een energieprijs bestaat), `mediaan_eur_kwh`,
`laagste_eur_kwh`, `hoogste_eur_kwh`.

Elke dag haalt een GitHub-actie (`.github/workflows/bijwerken.yml`) de NDW-bestanden op en rekent de prijzen uit met
`berekening.py`. Meestal draait die in de middag.

## Anders gerekend vanaf 1 januari 2027

De rijen met `dag` vanaf 2027-01-01 volgen dezelfde regels als [tankschrift.nl/laden](https://tankschrift.nl/laden/).
De rijen van 3 tot en met 31 december 2026 zijn met de oude regels gemaakt en blijven staan zoals ze waren.

| | tot en met 31 december 2026 | vanaf 1 januari 2027 |
|---|---|---|
| meer tarieven bij een stekker | het laagste wint, ook als het vervangen of verlopen is | alleen wat nu geldt; een nieuw tarief vervangt het oude |
| begin- of einddatum bij een prijs | gezien als voorwaarde, dus het punt telde niet mee | zegt alleen wanneer de prijs geldt |
| minimum- of maximumprijs per sessie | niet naar gekeken | het punt telt niet mee |
| exploitant komt in de lijst | vanaf 300 punten met een prijs | vanaf 300 punten, en minstens 15% van al zijn punten |

Daardoor staan Vattenfall InCharge, Eneco en Interparking er pas vanaf 1 januari 2027 in. Dat zij er eerder niet staan, betekent niet
dat ze toen geen prijs hadden. Vergelijk je een exploitant over de jaarwisseling heen, kijk dan ook of
`met_eenvoudig_tarief` verspringt.

## Goed om te weten

Alle prijzen in deze bestanden zijn **zonder btw**, zoals NDW ze levert; tel er 21% bij op voor de prijs aan de
paal. `laagste_eur_kwh` en `hoogste_eur_kwh` zijn het eerste en derde kwartiel (een kwart van de punten is
goedkoper of duurder), niet de uiterste prijzen. Prijzen per gemeente, inclusief btw:
[laadindex.clardale.com/laadprijs](https://laadindex.clardale.com/laadprijs).

Let op wat dit is: de paalprijs zonder pas of abonnement ("ad hoc"), alleen punten met een eenvoudig
tarief (geen starttarief, tijd- of parkeerkosten, geen tijdvakken) en alleen exploitanten met genoeg
punten. De site haalt de prijzen op een ander uur op, dus het aantal punten kan daar
iets verschillen. Het is dus niet wat een laadpas kost.

```python
import csv, urllib.request
url = "https://raw.githubusercontent.com/clardale/laadprijzen-nl/main/data/laatste.csv"
rijen = list(csv.DictReader(urllib.request.urlopen(url).read().decode().splitlines()))
print(min(rijen, key=lambda r: float(r["mediaan_eur_kwh"]))["exploitant"])
```

Uitleg en de prijzen op een pagina: [tankschrift.nl/laden](https://tankschrift.nl/laden/).
