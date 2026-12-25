"""Macht aus der Textausgabe der Skripte Zahlen und Listen. Kein GTK, kein Netzwerk."""
import calendar
import re
import time
from dataclasses import dataclass, field

from . import herkunft
from .i18n import tr, zahl


@dataclass
class Metriken:
    cpu_roh: tuple = (0, 0)          # (gesamt, untätig) in Ticks
    netz_roh: tuple = (0, 0)         # (empfangen, gesendet) in Bytes
    laufzeit: float = 0
    kerne: int = 1
    last: str = ""
    ram_gesamt: int = 0              # Bytes
    ram_belegt: int = 0
    swap_gesamt: int = 0
    swap_belegt: int = 0
    platten: list = field(default_factory=list)   # (Einhängepunkt, Typ, gesamt, belegt, Prozent)
    cpu: float | None = None         # Prozent, erst ab der zweiten Messung bekannt
    runter: float | None = None      # Bytes pro Sekunde
    hoch: float | None = None

    @property
    def ram(self):
        return 100 * self.ram_belegt / self.ram_gesamt if self.ram_gesamt else 0

    @property
    def platte(self):
        """Füllstand des vollsten Dateisystems."""
        return max((p[4] for p in self.platten), default=0)


@dataclass
class Update:
    name: str
    neu: str
    alt: str
    sicherheit: bool


ZERTIFIKAT_WARNUNG = 21     # Tage. Let's Encrypt erneuert schon 30 Tage vorher.


@dataclass
class Zertifikat:
    name: str
    port: int
    ablauf: float            # Unixzeit

    @property
    def tage(self):
        return int((self.ablauf - time.time()) // 86400)

    @property
    def warnung(self):
        return "abgelaufen" if self.ablauf <= time.time() else "bald" if self.tage < ZERTIFIKAT_WARNUNG else ""


@dataclass
class System:
    os: str = ""
    kernel: str = ""
    arch: str = ""
    release: str = ""                # neue Ubuntu-Version, z. B. "26.04.1 LTS"; leer = keine bekannt
    neustart: str = ""               # Grund, leer = nicht nötig
    fehler: list = field(default_factory=list)
    updates: list = field(default_factory=list)
    gehalten: list = field(default_factory=list)
    listenalter: int | None = None   # Sekunden
    zertifikate: list = field(default_factory=list)   # bald ablaufende zuerst
    internet: float | None = None    # Antwortzeit in ms, -1 = keine Antwort, None = nicht messbar


def abschnitte(text):
    teile, zeilen = {}, []
    for z in text.splitlines():
        if z.startswith("@@"):
            zeilen = teile.setdefault(z[2:].strip(), [])
        else:
            zeilen.append(z)
    if "fertig" not in teile:
        raise ValueError(tr("Der Server hat unvollständig geantwortet."))
    return teile


def metriken(text, vorher=None):
    a = abschnitte(text)
    m = Metriken()
    # Felder 9 und 10 (guest) stecken schon in user und nice.
    ticks = [int(x) for x in a["cpu"][0].split()[1:9]]
    m.cpu_roh = (sum(ticks), ticks[3] + (ticks[4] if len(ticks) > 4 else 0))
    m.kerne = int((a["kerne"] or ["1"])[0]) or 1
    mem = {z.split(":")[0]: int(z.split()[1]) * 1024 for z in a["speicher"]}
    m.ram_gesamt = mem.get("MemTotal", 0)
    m.ram_belegt = m.ram_gesamt - mem.get("MemAvailable", 0)
    m.swap_gesamt = mem.get("SwapTotal", 0)
    m.swap_belegt = m.swap_gesamt - mem.get("SwapFree", 0)
    m.last = " ".join(a["last"][0].split()[:3])
    m.laufzeit = float(a["laufzeit"][0].split()[0])

    karte = a["route"][0].strip() if a["route"] else None
    rx = tx = 0
    for z in a["netz"][2:]:
        name, _, rest = z.partition(":")
        w = rest.split()
        if len(w) >= 9 and (name.strip() == karte if karte else name.strip() != "lo"):
            rx, tx = rx + int(w[0]), tx + int(w[8])
    m.netz_roh = (rx, tx)

    gesehen = set()
    for z in a["platten"]:
        w = z.split(None, 6)
        if len(w) < 7 or w[0] in gesehen or not int(w[2]):
            continue
        gesehen.add(w[0])
        m.platten.append((w[6], w[1], int(w[2]) * 1024, int(w[3]) * 1024, float(w[5].rstrip("%"))))

    # Nach einem Neustart zählen die Zähler wieder von vorn, dann erst die nächste Messung nutzen.
    if vorher and m.laufzeit > vorher.laufzeit:
        ges = m.cpu_roh[0] - vorher.cpu_roh[0]
        frei = m.cpu_roh[1] - vorher.cpu_roh[1]
        if ges > 0:
            m.cpu = min(100.0, max(0.0, 100 * (1 - frei / ges)))
        sek = m.laufzeit - vorher.laufzeit
        m.runter = max(0, rx - vorher.netz_roh[0]) / sek
        m.hoch = max(0, tx - vorher.netz_roh[1]) / sek
    return m


def _variante(kernel):
    """6.12.57+deb13-cloud-amd64 -> cloud-amd64"""
    t = re.search(r"-([a-z][a-z0-9_-]*)$", kernel)
    return t.group(1) if t else ""


def updates(zeilen):
    liste = []
    for z in zeilen:
        t = re.match(r"([^/\s]+)/(\S+) (\S+) \S+ \[upgradable from: ([^\]]+)\]", z)
        if t:
            liste.append(Update(t[1], t[3], t[4], "-security" in t[2]))
    return sorted(liste, key=lambda u: (not u.sicherheit, u.name))


def system(text):
    a = abschnitte(text)
    s = System()
    os = dict(z.split("=", 1) for z in a["os"] if "=" in z)
    s.os = os.get("PRETTY_NAME", tr("Unbekannt")).strip('"')
    s.kernel, s.arch = (a["kernel"] + ["", ""])[:2]
    passend = [k for k in a["kernel_neu"] if _variante(k) == _variante(s.kernel)]
    if a["neustart"]:
        s.neustart = tr("Ein installiertes Update verlangt einen Neustart.")
    elif passend and passend[-1] != s.kernel:
        s.neustart = tr("Neuer Kernel {} ist installiert, aktiv ist noch {}.").format(passend[-1], s.kernel)
    t = re.search(r"New release '([^']+)' available", "\n".join(a.get("release", [])))
    # Nach dem Versionssprung kann der alte Hinweis noch eine Weile liegen bleiben.
    if t and not t[1].startswith(os.get("VERSION_ID", "-").strip('"')):
        s.release = t[1]
    s.fehler = [z for z in a["fehler"] if z]
    s.updates = updates(a["updates"])
    s.gehalten = [z for z in a["gehalten"] if z]
    s.listenalter = int(a["listenalter"][0]) if a["listenalter"] else None
    s.zertifikate = zertifikate(a.get("zertifikate", []))
    if a["internet"]:
        s.internet = -1 if a["internet"][0] == "nein" else float(a["internet"][0])
    return s


def zertifikate(zeilen):
    monate = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    liste = {}
    for z in zeilen:
        # strptime hängt von der Sprache des Geräts ab, darum von Hand.
        t = re.search(r"notAfter=(\w{3}) +(\d+) (\d+):(\d+):(\d+) (\d{4}) GMT", z)
        if not t or t[1] not in monate:
            continue
        ablauf = calendar.timegm((int(t[6]), monate.index(t[1]) + 1, int(t[2]), int(t[3]), int(t[4]), int(t[5])))
        name = re.search(r"CN ?= ?([^,\t]+)", z) or re.search(r"DNS:([^,\s]+)", z)
        c = Zertifikat(name[1].strip() if name else tr("Unbekannt"), int(z.split("\t")[0]), ablauf)
        liste.setdefault((c.name, c.ablauf), c)
    return sorted(liste.values(), key=lambda c: c.ablauf)


def zertifikat_text(z):
    if z.warnung == "abgelaufen":
        return tr("{} ist abgelaufen").format(z.name)
    return tr("{}: noch {} Tage gültig").format(z.name, z.tage) if z.tage != 1 else tr("{}: noch 1 Tag gültig").format(z.name)


def software(text):
    """(Name, Version, Bytes, Beschreibung, sauber installiert, Herkunft). Entfernte mit Restkonfiguration fehlen."""
    a = abschnitte(text)
    liste, pakete = [], {}
    for z in a["pakete"]:
        w = z.split("\t")
        if len(w) == 9 and w[0][1:2] not in ("c", "n"):
            liste.append((w[1], w[2], int(w[3] or 0) * 1024, w[4], w[0][1:2] == "i" and not w[0][2:].strip()))
            pakete[w[1].split(":")[0]] = (w[5], w[6] == "yes", w[7], w[8])
    woher = herkunft.bestimmen(pakete, a["manuell"], a["verlauf"], (a["erststart"] or [""])[0])
    return [(*p, woher[p[0].split(":")[0]]) for p in liste]


def dienste(text):
    """(Name, aktiv, Detail, Beschreibung), fehlgeschlagene zuerst."""
    liste = []
    for z in text.splitlines():
        w = z.split(None, 4)
        if len(w) >= 4 and w[1] != "not-found":
            liste.append((w[0].removesuffix(".service"), w[2], w[3], w[4] if len(w) > 4 else ""))
    rang = {"failed": 0, "active": 1}
    return sorted(liste, key=lambda d: (rang.get(d[1], 2), d[0]))


def vorschau(text):
    """Ergebnis von apt-get -s: (aktualisiert, neu, entfernt)"""
    neu, alt, weg = [], [], []
    for z in text.splitlines():
        w = z.split()
        if z.startswith("Inst ") and len(w) > 2:
            (alt if w[2].startswith("[") else neu).append(w[1])
        elif z.startswith("Remv ") and len(w) > 1:
            weg.append(w[1])
    return alt, neu, weg


def apt_cache(text):
    """Größe der heruntergeladenen Paketdateien in Bytes, aus der Vorschau zum Aufräumen."""
    t = re.search(r"^@@cache (\d+)$", text, re.M)
    # Ein leerer Ordner belegt selbst ein paar KB.
    return int(t[1]) * 1024 if t and int(t[1]) > 64 else 0


def laufender_kernel_faellt_weg(text):
    """apt schützt ihn normalerweise selbst. Falls nicht, soll Kleeblatt nicht mitmachen."""
    t = re.search(r"^@@laeuft (\S+)$", text, re.M)
    return bool(t) and any(p.startswith("linux-") and p.endswith("-" + t[1]) for p in vorschau(text)[2])


def groesse(b, takt=""):
    for e in ("B", "KB", "MB", "GB", "TB"):
        if b < 1024 or e == "TB":
            return f"{b:.0f} {e}{takt}" if e in ("B", "KB") or b >= 100 else zahl(f"{b:.1f} {e}{takt}")
        b /= 1024


def dauer(s):
    s = int(s)
    if s >= 86400:
        t = s // 86400
        return tr("{} Tag, {} Std." if t == 1 else "{} Tage, {} Std.").format(t, s % 86400 // 3600)
    if s >= 3600:
        return tr("{} Std., {} Min.").format(s // 3600, s % 3600 // 60)
    return tr("{} Min.").format(max(1, s // 60))
