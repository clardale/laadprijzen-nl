"""Berekening van de laadprijzen per exploitant uit de open NDW-tarieven (CC0).

Dezelfde regels als op tankschrift.nl/laden, alleen zonder btw. Een tarief telt als het op dit moment geldt en
alleen uit een energieprijs bestaat. Een begin- of einddatum zegt wanneer de prijs geldt en is geen voorwaarde."""
import math
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

REDELIJK = (0.05, 1.5)
MINIMUM = 300
MINIMUM_DEEL = 0.15  # van alle punten van de exploitant: een prijs bij 340 van de 23.480 punten is niet zijn prijs
HIER = ZoneInfo("Europe/Amsterdam")
VROEGST = datetime.min.replace(tzinfo=timezone.utc)


def _moment(tekst) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(tekst))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def geldt(tarief: dict, nu: datetime) -> bool:
    """Is dit tarief al ingegaan en nog niet verlopen?"""
    begin, eind = _moment(tarief.get("start_date_time")), _moment(tarief.get("end_date_time"))
    return (begin is None or begin <= nu) and (eind is None or nu < eind)


def geldende(tarieven: list[dict], nu: datetime) -> list[dict]:
    """De tarieven van een stekker die nu gelden. Een nieuw tarief vervangt het oude: de laatste begintijd wint."""
    nu_geldig = [t for t in tarieven if geldt(t, nu)]
    begin = [_moment(t.get("start_date_time")) or VROEGST for t in nu_geldig]
    return [t for t, b in zip(nu_geldig, begin) if b == max(begin)]


def _voorwaarden(element: dict) -> dict:
    """De ingevulde voorwaarden; OCPI schrijft ook de lege velden op."""
    return {k: v for k, v in (element.get("restrictions") or {}).items() if v is not None and v != "" and v != []}


def _van_vandaag(elementen: list[dict], dag: str) -> list[dict]:
    """De elementen die op deze dag gelden. De einddatum telt zelf niet mee (OCPI), behalve als er dan niets geldt."""
    begonnen = [
        (e, str(v.get("end_date") or "9999"))
        for e in elementen
        if str((v := _voorwaarden(e)).get("start_date") or "") <= dag
    ]
    return [e for e, eind in begonnen if dag < eind] or [e for e, eind in begonnen if dag == eind]


def eenvoudige_prijs(tarief: dict, nu: datetime) -> float | None:
    """De energieprijs per kWh, zonder btw, als dit tarief alleen uit energie bestaat, anders None."""
    elementen = _van_vandaag(tarief.get("elements") or [], nu.astimezone(HIER).date().isoformat())
    if len(elementen) != 1 or set(_voorwaarden(elementen[0])) - {"start_date", "end_date"}:
        return None
    if tarief.get("min_price") or tarief.get("max_price"):
        return None
    prijzen = {c["type"]: c["price"] for c in elementen[0].get("price_components") or []}
    if any(prijzen.get(soort) for soort in ("FLAT", "TIME", "PARKING_TIME")):
        return None
    if set(prijzen) - {"ENERGY", "FLAT", "TIME", "PARKING_TIME"}:
        return None
    energie = prijzen.get("ENERGY")
    if isinstance(energie, bool) or not isinstance(energie, (int, float)) or not math.isfinite(energie):
        return None
    return float(energie) if REDELIJK[0] < energie < REDELIJK[1] else None


def partij_van(rij: dict) -> tuple[str, str]:
    """Een tarief-id is alleen binnen een OCPI-partij uniek: land en partij horen bij de sleutel."""
    return (str(rij.get("country_code") or ""), str(rij.get("party_id") or ""))


def prijsindex(
    locaties: list[dict], tarieven: list[dict], minimum: int = MINIMUM, nu: datetime | None = None
) -> list[dict]:
    """Per exploitant: punten, gemeten, mediaan en kwartielen (€/kWh zonder btw); goedkoopste eerst."""
    nu = nu or datetime.now(timezone.utc)
    per_id = {partij_van(t) + (t["id"],): t for t in tarieven}

    def stekkerprijs(partij: tuple[str, str], stekker: dict) -> float | None:
        sleutels = [partij + (i,) for i in stekker.get("tariff_ids") or []]
        van_nu = geldende([per_id[k] for k in sleutels if k in per_id], nu)
        return min((p for t in van_nu if (p := eenvoudige_prijs(t, nu)) is not None), default=None)

    punten: dict[str, int] = defaultdict(int)
    prijzen: dict[str, list[float]] = defaultdict(list)
    for loc in locaties:
        naam = ((loc.get("operator") or {}).get("name") or "").strip() or "(onbekend)"
        for evse in loc.get("evses") or []:
            punten[naam] += 1
            gevonden = [
                p for c in evse.get("connectors") or [] if (p := stekkerprijs(partij_van(loc), c)) is not None
            ]
            if gevonden:
                prijzen[naam].append(min(gevonden))
    rijen = []
    for naam, lijst in prijzen.items():
        if len(lijst) < minimum or len(lijst) < MINIMUM_DEEL * punten[naam] or naam == "(onbekend)":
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
