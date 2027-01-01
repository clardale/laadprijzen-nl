"""python3 -m unittest: de regels die de dataset met tankschrift.nl/laden deelt."""
import unittest
from datetime import datetime, timezone

from berekening import prijsindex

NU = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def tarief(id_, prijs, partij="AAA", voorwaarden=None, **velden):
    element = {"price_components": [{"type": "ENERGY", "price": prijs}], "restrictions": voorwaarden}
    return {"country_code": "NL", "party_id": partij, "id": id_, "elements": [element], **velden}


def mediaan(tarieven, ids, punten=4):
    evse = {"connectors": [{"tariff_ids": ids}]}
    plek = {"country_code": "NL", "party_id": "AAA", "operator": {"name": "A"}, "evses": [evse] * punten}
    rijen = prijsindex([plek], tarieven, minimum=1, nu=NU)
    return rijen[0]["mediaan"] if rijen else None


class Regels(unittest.TestCase):
    def test_nieuw_tarief_vervangt_het_goedkopere_oude(self):
        oud = tarief("oud", 0.30, start_date_time="2026-01-01T00:00:00Z")
        nieuw = tarief("nieuw", 0.40, start_date_time="2027-01-01T00:00:00Z")
        self.assertEqual(mediaan([oud, nieuw], ["oud", "nieuw"]), 0.40)

    def test_verlopen_en_toekomstig_tarief_tellen_niet(self):
        self.assertIsNone(mediaan([tarief("a", 0.3, end_date_time="2026-12-31T22:00:00Z")], ["a"]))
        self.assertIsNone(mediaan([tarief("a", 0.3, start_date_time="2027-02-01T00:00:00Z")], ["a"]))

    def test_begindatum_is_geen_voorwaarde_maar_een_tijdvak_wel(self):
        self.assertEqual(mediaan([tarief("a", 0.3, voorwaarden={"start_date": "2026-07-01"})], ["a"]), 0.3)
        self.assertIsNone(mediaan([tarief("a", 0.3, voorwaarden={"start_time": "18:00"})], ["a"]))

    def test_minimumprijs_per_sessie_telt_niet(self):
        self.assertIsNone(mediaan([tarief("a", 0.3, min_price={"excl_vat": 1})], ["a"]))

    def test_zelfde_id_bij_een_andere_partij(self):
        self.assertEqual(mediaan([tarief("a", 0.3), tarief("a", 0.9, partij="BBB")], ["a"]), 0.3)


if __name__ == "__main__":
    unittest.main()
