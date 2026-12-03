"""Berekening van de laadprijzen per exploitant uit de open NDW-tarieven (CC0).

Dezelfde berekening als op tankschrift.nl/laden. Alleen een eenvoudig tarief telt: één element zonder
voorwaarden, alleen een energieprijs."""
import statistics
from collections import defaultdict

REDELIJK = (0.05, 1.5)
MINIMUM = 300


def eenvoudige_prijs(tarief: dict) -> float | None:
    """De energieprijs per kWh als dit tarief alleen uit energie bestaat, anders None."""
    elementen = tarief.get("elements") or []
    if len(elementen) != 1 or elementen[0].get("restrictions"):
        return None
    prijzen = {
        c["type"]: c["price"] for c in elementen[0].get("price_components") or []
    }
    if any(prijzen.get(soort) for soort in ("FLAT", "TIME", "PARKING_TIME")):
        return None
    if set(prijzen) - {"ENERGY", "FLAT", "TIME", "PARKING_TIME"}:
        return None
    energie = prijzen.get("ENERGY")
    if energie is None or not REDELIJK[0] < energie < REDELIJK[1]:
        return None
    return float(energie)


def prijsindex(
    locaties: list[dict], tarieven: list[dict], minimum: int = MINIMUM
) -> list[dict]:
    """Per exploitant: punten, gemeten, mediaan en kwartielen (€/kWh); goedkoopste eerst."""
    prijs_per_tarief = {}
    for t in tarieven:
        p = eenvoudige_prijs(t)
        if p is not None:
            prijs_per_tarief[t["id"]] = p
    punten: dict[str, int] = defaultdict(int)
    prijzen: dict[str, list[float]] = defaultdict(list)
    for loc in locaties:
        naam = ((loc.get("operator") or {}).get("name") or "").strip() or "(onbekend)"
        for evse in loc.get("evses") or []:
            punten[naam] += 1
            gevonden = [
                prijs_per_tarief[i]
                for c in evse.get("connectors") or []
                for i in c.get("tariff_ids") or []
                if i in prijs_per_tarief
            ]
            if gevonden:
                prijzen[naam].append(min(gevonden))
    rijen = []
    for naam, lijst in prijzen.items():
        if len(lijst) < minimum or naam == "(onbekend)":
            continue
        k = statistics.quantiles(lijst, n=4)
        rijen.append(
            {
                "naam": naam,
                "punten": punten[naam],
                "gemeten": len(lijst),
                "mediaan": round(statistics.median(lijst), 3),
                "laag": round(k[0], 3),
                "hoog": round(k[2], 3),
            }
        )
    return sorted(rijen, key=lambda r: (r["mediaan"], r["naam"]))
