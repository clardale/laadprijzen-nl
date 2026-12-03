"""Haalt de NDW-bestanden op en voegt de prijzen van vandaag toe aan data/geschiedenis.csv.

Schrijft ook data/laatste.csv. Een dag komt één keer voor in de geschiedenis."""
import csv, gzip, json, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path

from berekening import prijsindex

LOCATIES = "https://opendata.ndw.nu/charging_point_locations_ocpi.json.gz"
TARIEVEN = "https://opendata.ndw.nu/charging_point_tariffs_ocpi.json.gz"
UIT = Path(__file__).parent / "data"
KOLOMMEN = ["dag", "exploitant", "laadpunten", "met_eenvoudig_tarief", "mediaan_eur_kwh", "laagste_eur_kwh", "hoogste_eur_kwh"]


def haal(url, pad, pogingen=5, wacht=90):
    # NDW geeft soms 429: even wachten en opnieuw.
    for poging in range(pogingen):
        if subprocess.run(["curl", "-sSf", "--max-time", "300", "-o", str(pad), url]).returncode == 0:
            break
        if poging == pogingen - 1:
            sys.exit(f"NDW-bestand niet opgehaald: {url}")
        time.sleep(wacht)
    with gzip.open(pad, "rt", encoding="utf-8") as f:
        return json.load(f)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        locaties = haal(LOCATIES, Path(tmp) / "l.gz")
        tarieven = haal(TARIEVEN, Path(tmp) / "t.gz")
    dag = datetime.now(timezone.utc).date().isoformat()
    rijen = [[dag, r["naam"], r["punten"], r["gemeten"], r["mediaan"], r["laag"], r["hoog"]] for r in prijsindex(locaties, tarieven)]
    if not rijen:
        sys.exit("geen enkele exploitant met genoeg eenvoudige prijzen")
    geschiedenis = UIT / "geschiedenis.csv"
    bekend = {r["dag"] for r in csv.DictReader(geschiedenis.open())} if geschiedenis.exists() else set()
    if not geschiedenis.exists():
        geschiedenis.write_text(",".join(KOLOMMEN) + "\n")
    if dag not in bekend:
        with geschiedenis.open("a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rijen)
    with (UIT / "laatste.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(KOLOMMEN)
        w.writerows(rijen)
    print(dag, len(rijen), "exploitanten")


main()
