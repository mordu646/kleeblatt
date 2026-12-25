"""Messwerte auf diesem Gerät aufheben, damit man langsame Entwicklungen sieht. Alle fünf Minuten ein Mittelwert."""
import math
import sqlite3
import time

from .pfade import ARCHIV

SCHRITT = 300
AUFHEBEN = 90 * 86400
WERTE = ("cpu", "ram", "platte", "runter", "hoch")


def schluessel(server):
    return f"{server.benutzer}@{server.adresse}:{server.port or ''}"


class Archiv:
    def __init__(self, pfad=ARCHIV):
        try:
            self._oeffnen(pfad)
        except (OSError, sqlite3.Error):       # lieber ohne Verlauf starten als gar nicht
            self._oeffnen(":memory:")
        self._sammeln = {}

    def _oeffnen(self, pfad):
        if pfad != ":memory:":
            pfad.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(pfad)
        self.db.execute("CREATE TABLE IF NOT EXISTS messung (server TEXT, zeit INTEGER, cpu REAL, ram REAL, platte REAL, "
                        "runter REAL, hoch REAL, PRIMARY KEY (server, zeit)) WITHOUT ROWID")
        self.db.execute("DELETE FROM messung WHERE zeit < ?", (time.time() - AUFHEBEN,))
        self.db.commit()

    def merken(self, server, m, jetzt=None):
        if m.cpu is None:
            return
        fach = int((jetzt or time.time()) // SCHRITT * SCHRITT)
        s = schluessel(server)
        alt, werte = self._sammeln.get(s, (fach, []))
        if alt != fach:
            self._schreiben(s, alt, werte)
            werte = []
        werte.append([getattr(m, k) for k in WERTE])
        self._sammeln[s] = (fach, werte)

    def _schreiben(self, s, fach, werte):
        if werte:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO messung VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (s, fach, *(sum(w) / len(werte) for w in zip(*werte))))

    def sichern(self):
        """Angefangene Mittelwerte beim Beenden nicht verlieren."""
        for s, (fach, werte) in self._sammeln.items():
            self._schreiben(s, fach, werte)
        self._sammeln = {}

    def lesen(self, server, spanne, punkte=240, jetzt=None):
        """{Wert: [(Zeit, Zahl)]}, auf höchstens so viele Punkte zusammengefasst"""
        jetzt = jetzt or time.time()
        breite = max(SCHRITT, math.ceil(spanne / punkte / SCHRITT) * SCHRITT)
        zeilen = self.db.execute(
            "SELECT zeit / ? * ? + ? / 2, avg(cpu), avg(ram), avg(platte), avg(runter), avg(hoch) FROM messung "
            "WHERE server = ? AND zeit >= ? GROUP BY zeit / ? ORDER BY 1",
            (breite, breite, breite, schluessel(server), jetzt - spanne, breite)).fetchall()
        return {k: [(z[0], z[i + 1]) for z in zeilen] for i, k in enumerate(WERTE)}, breite


class DemoArchiv:
    """Erfundener Verlauf für die Demo."""
    def merken(self, server, m, jetzt=None):
        pass

    def sichern(self):
        pass

    def lesen(self, server, spanne, punkte=240, jetzt=None):
        jetzt = jetzt or time.time()
        breite = max(SCHRITT, spanne / punkte)
        aus = {k: [] for k in WERTE}
        for i in range(int(spanne / breite)):
            t = jetzt - spanne + (i + .5) * breite
            if .55 < i * breite / spanne < .62:      # da lief Kleeblatt nicht
                continue
            tag, alter = math.sin(t / 86400 * 2 * math.pi), (jetzt - t) / 86400
            zitter = math.sin(t / 977) + math.sin(t / 3011)
            for k, w in (("cpu", 22 + 9 * tag + 4 * zitter), ("ram", 44 + 4 * tag + zitter), ("platte", 41 - .55 * alter),
                         ("runter", 3e5 * (1.3 + tag + .2 * zitter)), ("hoch", 9e4 * (1.4 + tag + .2 * zitter))):
                aus[k].append((t, max(0, w)))
        return aus, breite
