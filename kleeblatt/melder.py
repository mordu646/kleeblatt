"""Entscheidet, wann eine Desktop-Benachrichtigung sinnvoll ist. Kein GTK, damit es sich testen lässt.

Gemeldet wird nur, was sich ändert, während Kleeblatt läuft. Was beim Start schon so war, steht auf der Karte.
"""
import time

from .auswertung import zertifikat_text
from .i18n import tr

WARTEN = 40              # Sekunden offline, bevor es eine Meldung gibt
RUHE_NACH_NEUSTART = 300
PLATTE_VOLL, PLATTE_WIEDER_GUT = 90, 87


class Melder:
    def __init__(self, senden, zurueckziehen, netz_da=lambda: True, uhr=time.monotonic):
        self.senden, self.zurueckziehen, self.netz_da, self.uhr = senden, zurueckziehen, netz_da, uhr
        self.stand = {}      # Beobachter -> dict

    def vergessen(self, b):
        self.stand.pop(b, None)

    def neustart_erwartet(self, b):
        self._von(b)["ruhe_bis"] = self.uhr() + RUHE_NACH_NEUSTART

    def _von(self, b):
        return self.stand.setdefault(b, dict(seit=None, offline=None, probleme=None, ruhe_bis=0))

    def pruefen(self, b, alle):
        s, name = self._von(b), b.server.name
        if b.status == "offline":
            self._offline(b, s, alle)
            return
        if b.status != "online":
            return
        if s["offline"]:
            if s["offline"] == "alle":
                # Das Netz ist zurück. Wer trotzdem wegbleibt, bekommt nach der Wartezeit eine eigene Meldung.
                self.zurueckziehen("alle")
                for x in alle:
                    self._von(x).update(offline=False, seit=self.uhr())
            else:
                self.zurueckziehen(self._kennung(b, "offline"))
                self.senden(self._kennung(b, "wieder"), tr("{} ist wieder erreichbar").format(name), "")
        s["seit"], s["offline"], s["ruhe_bis"] = None, False, 0
        if b.system and b.metriken:
            self._probleme(b, s)

    @staticmethod
    def _kennung(b, was):
        return f"{b.server.name}-{was}"

    def _offline(self, b, s, alle):
        if s["offline"] is None:            # war beim Start schon weg
            s["offline"] = False
            s["seit"] = float("inf")
        if not self.netz_da() or self.uhr() < s["ruhe_bis"]:
            if s["seit"] != float("inf"):
                s["seit"] = None
            return
        if s["seit"] is None:
            s["seit"] = self.uhr()
        if s["offline"] or self.uhr() - s["seit"] < WARTEN:
            return
        if len(alle) > 1 and all(x.status == "offline" for x in alle):
            schon = any(self._von(x)["offline"] == "alle" for x in alle)
            for x in alle:
                self._von(x)["offline"] = self._von(x)["offline"] or "alle"
            if not schon:
                self.senden("alle", tr("Kein Server ist erreichbar"), tr("Vielleicht liegt es am Netz dieses Geräts."))
        else:
            s["offline"] = True
            self.senden(self._kennung(b, "offline"), tr("{} ist nicht erreichbar").format(b.server.name), "")

    def _probleme(self, b, s):
        alt, name = s["probleme"], b.server.name
        neu = {("dienst", d): (tr("Dienst auf {} fehlgeschlagen").format(name), d) for d in b.system.fehler}
        grenze = PLATTE_WIEDER_GUT if alt and ("platte", "") in alt else PLATTE_VOLL
        if b.metriken.platte >= grenze:
            neu["platte", ""] = (tr("Speicher auf {} fast voll").format(name), tr("{} % belegt").format(round(b.metriken.platte)))
        for z in b.system.zertifikate:
            if z.warnung:
                # Der Zustand gehört zum Schlüssel: Nach "läuft bald ab" soll "abgelaufen" noch einmal gemeldet werden.
                neu["zertifikat", z.name, z.warnung] = (tr("Zertifikat auf {}").format(name), zertifikat_text(z))
        for k in neu.keys() - (alt if alt is not None else neu.keys()):
            self.senden(self._kennung(b, "-".join(k)), *neu[k])
        for k in (alt or set()) - neu.keys():
            self.zurueckziehen(self._kennung(b, "-".join(k)))
        s["probleme"] = set(neu)
