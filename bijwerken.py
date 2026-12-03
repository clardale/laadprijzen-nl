"""Voegt de laadprijzen van vandaag toe aan data/geschiedenis.csv en schrijft data/laatste.csv.

Leest de uitkomst van `python -m tanken laadprijzen` (NDW-tarieven, CC0). Een dag komt één keer voor."""
import csv, json, sys
from pathlib import Path

bron = Path(sys.argv[1])
uit = Path(__file__).parent / "data"
KOLOMMEN = ["dag", "exploitant", "laadpunten", "met_eenvoudig_tarief", "mediaan_eur_kwh", "laagste_eur_kwh", "hoogste_eur_kwh"]
d = json.loads(bron.read_text())
rijen = [[d["dag"], r["naam"], r["punten"], r["gemeten"], r["mediaan"], r["laag"], r["hoog"]] for r in d["rijen"]]
geschiedenis = uit / "geschiedenis.csv"
bekend = set()
if geschiedenis.exists():
    bekend = {r["dag"] for r in csv.DictReader(geschiedenis.open())}
else:
    geschiedenis.write_text(",".join(KOLOMMEN) + "\n")
if d["dag"] not in bekend:
    with geschiedenis.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rijen)
with (uit / "laatste.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(KOLOMMEN)
    w.writerows(rijen)
print(d["dag"], len(rijen), "exploitanten", "nieuw" if d["dag"] not in bekend else "al bekend")
