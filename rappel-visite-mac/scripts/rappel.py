"""Contrôle local pour le skill Messages. Aucun accès réseau, agenda ou envoi."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from string import Template
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PARIS = ZoneInfo("Europe/Paris")


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def field(event, key):
    value = event.get(key)
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(key)
    return value.strip()


UTC = dt.timezone.utc


def instant(start, rule, zone):
    delay = rule.get("minutes_avant")
    days = rule.get("jours_avant")
    if set(rule) == {"minutes_avant"} and type(delay) is int and 1 <= delay <= 525600:
        return start.astimezone(UTC) - dt.timedelta(minutes=delay)
    if (set(rule) != {"jours_avant", "heure"} or type(days) is not int
            or not 0 <= days <= 365 or not re.fullmatch(r"[0-2][0-9]:[0-5][0-9]", field(rule, "heure"))):
        raise ValueError("horaire à préciser")
    local = dt.datetime.combine(start.date() - dt.timedelta(days=days),
                                dt.time.fromisoformat(rule["heure"]), tzinfo=zone)
    if local.utcoffset() != local.replace(fold=1).utcoffset():
        raise ValueError("heure locale ambiguë ou inexistante")
    return local.astimezone(UTC)


def render(event, key, values):
    try:
        return Template(field(event, key)).substitute(values)
    except KeyError as exc:
        raise ValueError("variable de modèle inconnue") from exc


def prepare(event, now):
    if event.get("status") != "confirmed" or event.get("visite") is not True:
        raise ValueError("visite non confirmée")
    if event.get("autorise") is not True:
        raise ValueError("contact non vérifié ou exclu")
    uid = field(event, "id")
    channel = field(event, "canal")
    choice = field(event, "choix")
    if channel not in ("sms", "mail") or choice not in (channel, "les_deux"):
        raise ValueError("canal non choisi")
    try:
        zone = ZoneInfo(field(event, "fuseau"))
    except ZoneInfoNotFoundError as exc:
        raise ValueError("fuseau inconnu") from exc
    start = dt.datetime.fromisoformat(field(event, "debut").replace("Z", "+00:00"))
    if start.tzinfo is None:
        raise ValueError("heure sans fuseau")
    start = start.astimezone(zone)
    rule = event.get("horaire")
    window = event.get("tolerance_minutes")
    manual = rule == {"mode": "manuel"}
    if not manual and (not isinstance(rule, dict) or type(window) is not int or not 0 <= window <= 1439):
        raise ValueError("horaire et retard accepté à préciser")
    due = None if manual else instant(start, rule, zone)
    if start.astimezone(UTC) <= now.astimezone(UTC) or (due and due >= start.astimezone(UTC)):
        raise ValueError("visite passée ou rappel trop tardif")
    name = field(event, "prenom")
    if not re.fullmatch(r"[^\W\d_]+(?:[ ’'-][^\W\d_]+)*", name):
        raise ValueError("prénom à vérifier")
    values = {"prenom": name, "date": start.strftime("%d/%m"),
              "heure": start.strftime("%Hh%M"), "signature": field(event, "signature")}
    if "lieu_public" in event:
        values["lieu"] = field(event, "lieu_public")
    text = render(event, "modele", values)
    data = {}
    if channel == "sms":
        target = re.sub(r"[ .()-]", "", field(event, "mobile"))
        target = re.sub(r"^(?:0033|0)", "+33", target)
        if not re.fullmatch(r"\+33[67][0-9]{8}", target):
            raise ValueError("mobile français incertain")
        data["mobile"] = target
    else:
        target = field(event, "email")
        if not re.fullmatch(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:[.][A-Za-z0-9-]+)+", target):
            raise ValueError("adresse mail unique à vérifier")
        data.update(email=target, objet=render(event, "objet", values))
    # Preserve the original SMS key so upgrades cannot replay previous sends.
    key = digest(uid) if channel == "sms" else digest(uid, channel)
    data.update(canal=channel, texte=text, cle=key, prevu=due.astimezone(zone).isoformat() if due else None,
                version=digest(choice, channel, target, start.isoformat(), text, data.get("objet"),
                               due.isoformat() if due else "manuel", window))
    return data


def reserve(db, item, now, tolerance):
    if item["prevu"] is None:
        raise ValueError("mode manuel, aperçu uniquement")
    due = dt.datetime.fromisoformat(item["prevu"]).astimezone(UTC)
    delta = now.astimezone(UTC) - due
    if not dt.timedelta() <= delta < dt.timedelta(minutes=tolerance + 1):
        raise ValueError("hors du créneau choisi")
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
            return {"etat": reserve(db, item, now, event.get("tolerance_minutes"))}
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
