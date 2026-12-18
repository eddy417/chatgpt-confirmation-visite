"""Contrôle local pour le skill Messages. Aucun accès réseau, agenda ou envoi."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def field(event, key):
    value = event.get(key)
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(key)
    return value.strip()


def prepare(event, now):
    if event.get("status") != "confirmed" or event.get("visite") is not True:
        raise ValueError("visite non confirmée")
    if event.get("autorise") is not True:
        raise ValueError("contact non vérifié ou exclu")
    uid = field(event, "id")
    phone = re.sub(r"[ .()-]", "", field(event, "mobile"))
    phone = re.sub(r"^(?:0033|0)", "+33", phone)
    if not re.fullmatch(r"\+33[67][0-9]{8}", phone):
        raise ValueError("mobile français incertain")
    start = dt.datetime.fromisoformat(field(event, "debut").replace("Z", "+00:00"))
    if start.tzinfo is None:
        raise ValueError("heure sans fuseau")
    start = start.astimezone(PARIS)
    now = now.astimezone(PARIS)
    if start.date() != now.date() + dt.timedelta(days=1):
        raise ValueError("hors de la journée de demain")
    name = field(event, "prenom")
    place = field(event, "lieu_public")
    sign = field(event, "signature")
    if not re.fullmatch(r"[^\W\d_]+(?:[ ’'-][^\W\d_]+)*", name):
        raise ValueError("prénom à vérifier")
    if len(place) > 140 or len(sign) > 60 or len(name) > 40:
        raise ValueError("texte à vérifier")
    text = (f"Bonjour {name}, je vous confirme notre visite de demain "
            f"{start:%d/%m} à {start:%Hh%M}. Point de rencontre : "
            f"{place}. Pouvez-vous me confirmer votre présence ? {sign}")
    return {"mobile": phone, "texte": text, "cle": digest(uid),
            "version": digest(phone, start.isoformat(), text)}


def reserve(db, item, now):
    if not (18 <= now.astimezone(PARIS).hour < 19):
        raise ValueError("hors du créneau de 18 h à 19 h")
    try:
        with db:
            db.execute("INSERT INTO rappels VALUES (?,?,?,?)",
                       (item["cle"], item["version"], "incertain", now.isoformat()))
    except sqlite3.IntegrityError:
        version, state = db.execute("SELECT version, etat FROM rappels WHERE cle=?",
                                    (item["cle"],)).fetchone()
        raise ValueError("doublon ou envoi incertain" if version == item["version"]
                         else "visite modifiée, rectificatif à valider")
    return "réservé"


def run(mode, event, now, home):
    item = prepare(event, now)
    if mode == "apercu":
        return item
    if mode not in ("reserver", "confirmer"):
        raise ValueError("commande inconnue")
    if event.get("version_validee") != item["version"] or event.get("cle_validee") != item["cle"]:
        raise ValueError("aperçu périmé ou non validé")
    os.umask(0o077)
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(home / "rappels.sqlite3")
    try:
        db.execute("CREATE TABLE IF NOT EXISTS rappels "
                   "(cle TEXT PRIMARY KEY, version TEXT, etat TEXT, horodatage TEXT)")
        if mode == "reserver":
            return {"etat": reserve(db, item, now)}
        with db:
            updated = db.execute("UPDATE rappels SET etat='envoyé', horodatage=? "
                                 "WHERE cle=? AND version=? AND etat='incertain'",
                                 (now.isoformat(), item["cle"], item["version"]))
            if not updated.rowcount:
                raise ValueError("aucune réservation correspondante")
        return {"etat": "envoyé"}
    finally:
        db.close()


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError("un seul événement attendu")
        result = run(sys.argv[1], data, dt.datetime.now(PARIS),
                     Path.home() / "Library/Application Support/ArianeAcademy/RappelsVisites")
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, IndexError, OSError, sqlite3.Error) as err:
        print(json.dumps({"bloque": str(err)}, ensure_ascii=False))
        sys.exit(1)
