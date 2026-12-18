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
                      lieu_public="Place du Marché", signature="Alex")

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

    def test_hour(self):
        self.validate()
        self.now = self.now.replace(hour=19)
        with self.assertRaises(ValueError):
            self.call("reserver")


if __name__ == "__main__":
    unittest.main()
