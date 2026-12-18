import datetime as dt
import tempfile
from pathlib import Path
import unittest
from rappel import PARIS, run


class TestVisite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "prive"
        self.now = dt.datetime(2027, 3, 27, 18, 0, tzinfo=PARIS)
        self.e = dict(id="agenda/fictif/01", visite=True, status="confirmed", autorise=True,
                      debut="2027-03-28T14:00:00Z", prenom="Camille", mobile="06 39 98 00 01",
                      lieu_public="Place du Marché", signature="Alex",
                      canal="sms", choix="sms", fuseau="Europe/Paris",
                      horaire={"jours_avant": 1, "heure": "18:00"}, tolerance_minutes=5,
                      modele="Bonjour $prenom, visite le $date à $heure, $lieu. $signature")

    def call(self, mode="apercu"):
        return run(mode, self.e, self.now, self.home)

    def validate(self):
        i = self.call()
        self.e.update(cle_validee=i["cle"], version_validee=i["version"])

    def test_preview(self):
        item = self.call()
        self.assertIn("16h00", item["texte"])
        self.assertEqual(item["mobile"], "+33639980001")
        self.assertFalse(self.home.exists())

    def test_invalid(self):
        for k, v in [("visite", False), ("status", "cancelled"), ("autorise", False),
                     ("debut", "2027-03-27T14:00:00Z"), ("debut", "2027-03-28T14:00"),
                     ("mobile", "0612"), ("lieu_public", ""), ("prenom", "A\nB")]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                run("apercu", dict(self.e, **{k: v}), self.now, self.home)

    def test_repeat(self):
        self.validate()
        self.call("reserver")
        with self.assertRaises(ValueError):
            self.call("reserver")
        self.call("confirmer")
        with self.assertRaises(ValueError):
            self.call("reserver")
        self.e["debut"] = "2027-03-28T15:00:00Z"
        self.validate()
        with self.assertRaisesRegex(ValueError, "modifiée"):
            self.call("reserver")

    def test_changed(self):
        self.validate()
        self.e["lieu_public"] = "Gare"
        with self.assertRaises(ValueError):
            self.call("reserver")

    def test_missing_choice(self):
        for key in ("choix", "canal", "horaire", "tolerance_minutes", "modele", "fuseau"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                run("apercu", {k: v for k, v in self.e.items() if k != key}, self.now, self.home)

    def test_mail_only(self):
        self.e.pop("mobile")
        self.e.update(choix="mail", canal="mail", email="test@example.org", objet="Visite du $date",
                      horaire={"jours_avant": 1, "heure": "16:30"})
        self.now = self.now.replace(hour=16, minute=30)
        self.assertEqual(self.call()["objet"], "Visite du 28/03")
        self.validate()
        self.call("reserver")

    def test_both(self):
        self.e["choix"] = "les_deux"
        self.validate()
        self.call("reserver")
        self.call("confirmer")
        self.e.update(canal="mail", email="test@example.org", objet="Visite")
        self.validate()
        self.call("reserver")
        with self.assertRaises(ValueError):
            self.call("reserver")

    def test_relative(self):
        self.e.update(horaire={"minutes_avant": 120})
        self.now = self.now.replace(day=28, hour=14)
        self.assertIn("14:00:00+02:00", self.call()["prevu"])
        self.validate()
        self.call("reserver")

    def test_invalid_rules(self):
        for rule in ({"jours_avant": 0, "heure": "17:00"},
                     {"jours_avant": 0, "heure": "02:30"}, {"minutes_avant": 0}):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                run("apercu", dict(self.e, horaire=rule), self.now, self.home)

    def test_wrong_channel_and_timing(self):
        self.e.update(canal="mail", email="test@example.org", objet="Visite")
        with self.assertRaises(ValueError):
            self.call()
        self.e.update(choix="mail")
        self.validate()
        self.e["horaire"]["heure"] = "18:01"
        with self.assertRaises(ValueError):
            self.call("reserver")

    def test_manual(self):
        self.e.pop("tolerance_minutes")
        self.e.pop("lieu_public")
        self.e.update(horaire={"mode": "manuel"}, modele="Bonjour $prenom, à $heure !")
        self.assertEqual(self.call()["texte"], "Bonjour Camille, à 16h00 !")
        self.validate()
        with self.assertRaisesRegex(ValueError, "manuel"):
            self.call("reserver")

    def test_two_times(self):
        self.e.update(choix="les_deux", canal="mail", email="test@example.org", objet="Visite")
        self.validate()
        self.call("reserver")
        self.call("confirmer")
        self.e.update(canal="sms", horaire={"minutes_avant":120})
        self.validate()
        with self.assertRaises(ValueError):
            self.call("reserver")
        self.now = self.now.replace(day=28, hour=14)
        self.call("reserver")

    def test_hour(self):
        self.validate()
        self.now = self.now.replace(hour=19)
        with self.assertRaises(ValueError):
            self.call("reserver")


if __name__ == "__main__":
    unittest.main()
