"""Wohin die Sicherungen gehen: ein Ordner auf diesem Gerät, Google Drive oder OneDrive (beide über rclone)."""
import configparser
import errno
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .i18n import tr
from .pfade import RCLONE_CONF
from .sicherung import ENDUNG, HINWEIS_ENDUNG, STUECK, hinweis_putzen, zeitpunkt
from .verbindung import Fehler

WURZEL = "Kleeblatt"
EIGENES_LAUFWERK = "https://graph.microsoft.com/v1.0/me/drive"
NAMEN = {"ordner": "Ordner auf diesem Gerät", "google": "Google Drive", "onedrive": "OneDrive"}


@dataclass
class Archivdatei:
    name: str       # Pfad unterhalb von Kleeblatt/
    groesse: int
    zeit: float
    hinweis: bool = False

    @property
    def server(self):
        return self.name.split("/")[0]


def _liste(paare):
    paare = list(paare)
    alle = {n for n, _g in paare}
    a = [Archivdatei(n, g, zeitpunkt(n), n + HINWEIS_ENDUNG in alle) for n, g in paare if n.endswith(ENDUNG) and n.count("/") == 1 and zeitpunkt(n)]
    return sorted(a, key=lambda x: x.zeit, reverse=True)


class Ordner:
    def __init__(self, pfad):
        self.oben, self.titel = Path(pfad), str(pfad)
        self.pfad = self.oben / WURZEL

    def _da(self):
        if not self.oben.is_dir():
            raise Fehler(tr("Der Zielordner ist nicht da: {}").format(self.oben))

    def liste(self):
        self._da()
        return _liste((str(p.relative_to(self.pfad)), p.stat().st_size) for p in self.pfad.glob("*/*") if p.is_file())

    def frei(self):
        self._da()
        return shutil.disk_usage(self.oben).free

    def _kopieren(self, von, nach, lauf, text):
        n, gesamt = 0, max(1, von.stat().st_size)
        with open(von, "rb") as q, open(nach, "wb") as z:
            while stueck := q.read(STUECK):
                lauf.pruefen()
                z.write(stueck)
                n += len(stueck)
                lauf.melden(text, n / gesamt)
            z.flush()
            try:
                os.fsync(z.fileno())
            except OSError as e:        # über Dateien eingebundene Freigaben kennen das nicht
                if e.errno not in (errno.EINVAL, errno.ENOTSUP, errno.ENOSYS):
                    raise

    def hochladen(self, datei, name, lauf):
        self._da()
        fertig = self.pfad / name
        teil = fertig.with_name(fertig.name + ".teil")
        try:
            fertig.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(datei, teil)        # gleiche Platte: kein zweites Mal kopieren, das spart auch den Platz dafür
            except OSError:
                self._kopieren(datei, teil, lauf, tr("Speichere am Ziel …"))
            teil.replace(fertig)
        except OSError as e:
            raise Fehler(tr("Speichern am Ziel fehlgeschlagen: {}").format(e.strerror)) from None
        finally:
            teil.unlink(missing_ok=True)

    def herunterladen(self, name, datei, lauf):
        try:
            self._kopieren(self.pfad / name, datei, lauf, tr("Hole das Archiv …"))
        except OSError as e:
            raise Fehler(tr("Das Archiv lässt sich nicht holen: {}").format(e.strerror)) from None

    def hinweis_schreiben(self, name, t):
        try:
            (self.pfad / (name + HINWEIS_ENDUNG)).write_text(t + "\n")
        except OSError as e:
            raise Fehler(tr("Speichern am Ziel fehlgeschlagen: {}").format(e.strerror)) from None

    def hinweis_lesen(self, name):
        return hinweis_datei(self.pfad / name)

    def loeschen(self, name):
        from gi.repository import Gio, GLib
        (self.pfad / (name + HINWEIS_ENDUNG)).unlink(missing_ok=True)
        try:
            Gio.File.new_for_path(str(self.pfad / name)).trash()
        except GLib.Error as e:
            raise Fehler(tr("Löschen fehlgeschlagen: {}").format(e.message)) from None


def hinweis_datei(archiv):
    """Hinweis neben einem Archiv auf diesem Gerät, leer wenn keiner da ist"""
    try:
        with open(f"{archiv}{HINWEIS_ENDUNG}", errors="replace") as f:
            return hinweis_putzen(f.read(2000))
    except OSError:
        return ""


def _rclone(*a):
    # Eigene Konfiguration, damit bestehende rclone-Zugänge unberührt bleiben.
    return ["rclone", "--config", str(RCLONE_CONF), "--contimeout", "15s", "--timeout", "60s", "--retries", "3", *a]


def _rclone_fehler(text):
    t = text.lower()
    if any(x in t for x in ("invalid_grant", "token expired", "couldn't fetch token", "unauthenticated", "invalid_client", "empty token")):
        return Fehler(tr("Die Anmeldung beim Cloud-Speicher gilt nicht mehr. Bitte im Menü unter „Sicherungen“ neu verbinden."), "anmeldung")
    if any(x in t for x in ("quota", "insufficient storage", "storagequotaexceeded")) and "rate" not in t:
        return Fehler(tr("Der Cloud-Speicher ist voll."))
    if any(x in t for x in ("no such host", "network is unreachable", "i/o timeout", "connection refused", "server misbehaving")):
        return Fehler(tr("Der Cloud-Speicher ist nicht erreichbar. Besteht eine Internetverbindung?"), "offline")
    zeilen = [z for z in text.strip().splitlines() if z.strip()]
    return Fehler(tr("rclone meldet: {}").format(re.sub(r"^[\d/]+ [\d:]+ \w+\s*: ", "", zeilen[-1])[:300]) if zeilen else tr("Unbekannter Fehler."))


def _aufruf(*a, zeit=120, eingabe=""):
    try:
        p = subprocess.run(_rclone(*a), capture_output=True, text=True, errors="replace", timeout=zeit, input=eingabe)
    except FileNotFoundError:
        raise Fehler(tr("Auf diesem Gerät fehlt das Programm {}.").format("rclone"), "rclone") from None
    except subprocess.TimeoutExpired:
        raise Fehler(tr("Der Cloud-Speicher antwortet nicht rechtzeitig."), "offline") from None
    return p


class Cloud:
    def __init__(self, art):
        self.art, self.titel = art, NAMEN[art]

    def _pfad(self, name=""):
        return f"{self.art}:{WURZEL}" + (f"/{name}" if name else "")

    def liste(self):
        p = _aufruf("lsjson", "-R", "--files-only", "--no-mimetype", self._pfad())
        if p.returncode == 3:           # der Ordner entsteht erst mit der ersten Sicherung
            return []
        if p.returncode:
            raise _rclone_fehler(p.stderr)
        return _liste((e["Path"], e["Size"]) for e in json.loads(p.stdout))

    def frei(self):
        p = _aufruf("about", "--json", f"{self.art}:")
        if p.returncode:
            raise _rclone_fehler(p.stderr)
        return json.loads(p.stdout).get("free")

    def _uebertragen(self, von, nach, lauf, text):
        try:
            p = lauf.starten(_rclone("copyto", "--stats", "1s", "--stats-one-line", "--stats-log-level", "NOTICE", von, nach),
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace")
        except FileNotFoundError:
            raise Fehler(tr("Auf diesem Gerät fehlt das Programm {}.").format("rclone"), "rclone") from None
        lauf.melden(text, None)
        letzte = []
        with p:
            for z in p.stderr:
                m = re.search(r"\b(\d+)%", z)
                if m:
                    lauf.melden(text, int(m[1]) / 100)
                elif "ERROR" in z or "CRITICAL" in z or "Failed" in z:
                    letzte = letzte[-5:] + [z]
        lauf.pruefen()
        if p.returncode:
            raise _rclone_fehler("".join(letzte))

    def hochladen(self, datei, name, lauf):
        """rclone vergleicht nach dem Hochladen die Prüfsumme."""
        self._uebertragen(str(datei), self._pfad(name), lauf, tr("Lade hoch zu {} …").format(self.titel))

    def herunterladen(self, name, datei, lauf):
        self._uebertragen(self._pfad(name), str(datei), lauf, tr("Hole das Archiv …"))

    def hinweis_schreiben(self, name, t):
        p = _aufruf("rcat", self._pfad(name + HINWEIS_ENDUNG), eingabe=t + "\n")
        if p.returncode:
            raise _rclone_fehler(p.stderr)

    def hinweis_lesen(self, name):
        p = _aufruf("cat", "--count", "2000", self._pfad(name + HINWEIS_ENDUNG), zeit=40)
        return "" if p.returncode else hinweis_putzen(p.stdout)

    def loeschen(self, name):
        p = _aufruf("deletefile", self._pfad(name))
        if p.returncode:
            raise _rclone_fehler(p.stderr)
        _aufruf("deletefile", self._pfad(name + HINWEIS_ENDUNG))       # gibt es nicht immer


def rclone_da():
    return bool(shutil.which("rclone"))


def verbunden(art):
    c = configparser.ConfigParser(interpolation=None)
    c.read(RCLONE_CONF)
    return c.has_option(art, "token")


def _onedrive_laufwerk():
    """Laufwerk des angemeldeten Kontos eintragen.

    rclone fragt dafür /me/drives ab und bietet alles an, was dort steht, auch interne Laufwerke von Microsoft, die sich nicht öffnen
    lassen. Ohne Terminal probiert es das endlos. /me/drive liefert genau das eigene.
    """
    c = configparser.ConfigParser(interpolation=None)
    c.read(RCLONE_CONF)
    zugang = json.loads(c["onedrive"]["token"])["access_token"]
    try:
        with urllib.request.urlopen(urllib.request.Request(EIGENES_LAUFWERK, headers={"Authorization": f"Bearer {zugang}"}), timeout=30) as a:
            d = json.load(a)
        werte = {**c["onedrive"], "drive_id": d["id"], "drive_type": d["driveType"]}
    except urllib.error.HTTPError as e:
        try:
            grund = json.load(e)["error"]
            grund = f"{grund.get('code', '')}: {grund.get('message', '')}"
        except (ValueError, KeyError, TypeError, AttributeError):
            grund = f"HTTP {e.code}"
        raise Fehler(tr("Die Anmeldung hat geklappt, aber Microsoft gibt das OneDrive nicht frei ({}). Öffne einmal onedrive.com mit diesem "
                        "Konto und verbinde dann neu.").format(grund)) from None
    except (OSError, ValueError, KeyError) as e:
        raise Fehler(tr("Die Anmeldung hat geklappt, aber die Abfrage des OneDrive nicht: {}").format(e)) from None
    _abschnitt(c, "onedrive", werte)


def verbinden(art, lauf, client_id="", client_secret=""):
    """Öffnet die Anmeldung im Browser und wartet auf das Ergebnis. Der Zugang steht danach in RCLONE_CONF, nur für diesen Benutzer lesbar."""
    werte = {"type": "drive", "client_id": client_id, "client_secret": client_secret, "scope": "drive.file"} if art == "google" else \
        {"type": "onedrive", "disable_site_permission": "true"}
    c = configparser.ConfigParser(interpolation=None)
    c.read(RCLONE_CONF)
    vorher = dict(c[art]) if c.has_section(art) else None
    _abschnitt(c, art, werte)
    ok = False
    try:
        # --non-interactive: rclone meldet sich an und hört bei der ersten offenen Frage auf. Ohne das beantwortet es Fragen
        # selbst mit der Vorgabe und wiederholt sie nach einem Fehler ohne Ende.
        try:
            p = lauf.starten(_rclone("config", "update", art, "config_is_local=true", "config_refresh_token=true", "--non-interactive"),
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace")
        except FileNotFoundError:
            raise Fehler(tr("Auf diesem Gerät fehlt das Programm {}.").format("rclone"), "rclone") from None
        lauf.melden(tr("Bitte im Browser anmelden und zustimmen …"), None)
        fehler = p.communicate()[1]
        lauf.pruefen()
        if p.returncode or not verbunden(art):
            raise _rclone_fehler(fehler)
        lauf.melden(tr("Prüfe den Zugang …"), None)
        if art == "onedrive":
            _onedrive_laufwerk()
        lauf.pruefen()
        Cloud(art).liste()
        ok = True
    finally:
        if not ok:
            c = configparser.ConfigParser(interpolation=None)
            c.read(RCLONE_CONF)
            _abschnitt(c, art, vorher)


def _abschnitt(c, art, werte):
    c.remove_section(art)
    if werte is not None:
        c[art] = werte
    RCLONE_CONF.parent.mkdir(parents=True, exist_ok=True)
    neu = RCLONE_CONF.with_suffix(".neu")
    neu.unlink(missing_ok=True)
    with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        c.write(f)
    neu.replace(RCLONE_CONF)


def trennen(art):
    """Zugang von diesem Gerät löschen. Die Dateien in der Cloud bleiben."""
    c = configparser.ConfigParser(interpolation=None)
    c.read(RCLONE_CONF)
    if c.has_section(art):
        _abschnitt(c, art, None)


def oeffnen(ziel):
    """Aus dem gemerkten Ziel ein Objekt machen, None wenn noch keins gewählt ist."""
    if not ziel:
        return None
    if ziel.get("art") == "ordner":
        return Ordner(ziel["pfad"])
    return Cloud(ziel["art"]) if ziel.get("art") in ("google", "onedrive") else None
