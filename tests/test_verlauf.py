import pathlib
import tempfile
import time
import unittest
from types import SimpleNamespace

from kleeblatt import auswertung, herkunft
from kleeblatt.archiv import Archiv
from kleeblatt.melder import Melder
from kleeblatt.verbindung import Server


class N(SimpleNamespace):
    __hash__ = object.__hash__


class Herkunft(unittest.TestCase):
    def test_drei_gruppen(self):
        pakete = {"bash": ("required", "yes", "libc6 (>= 2.38)", ""), "libc6": ("optional", "", "", ""),
                  "nginx": ("optional", "", "nginx-common (= 1), httpd-helfer | nix", ""), "nginx-common": ("optional", "", "", ""),
                  "apache2-bin": ("optional", "", "", "httpd-helfer (= 2)"), "snapd": ("optional", "", "", ""), "htop": ("optional", "", "", "")}
        verlauf = ["Start-Date: 2024-01-01  10:00:00", "Commandline: apt-get install snapd", "Install: snapd:arm64 (2.6)",
                   "Start-Date: 2025-01-01  10:00:00", "Commandline: apt install nginx",
                   "Install: nginx:arm64 (1), nginx-common:arm64 (1, automatic)"]
        e = herkunft.bestimmen(pakete, ["nginx", "snapd", "htop:arm64"], verlauf, "2024-06-01 00:00:00")
        self.assertEqual(e, {"bash": "system", "libc6": "system", "snapd": "system", "nginx": "selbst", "htop": "selbst",
                             "nginx-common": "dazu", "apache2-bin": "dazu"})


class Zertifikate(unittest.TestCase):
    def test_warnstufen(self):
        def z(tage):
            ende = time.strftime("%b %d %H:%M:%S %Y", time.gmtime(time.time() + tage * 86400))
            return auswertung.zertifikate([f"443\tnotAfter={ende} GMT\tsubject=CN=a.example.org\t"])[0]
        self.assertEqual([z(t).warnung for t in (60, 10, -2)], ["", "bald", "abgelaufen"])
        self.assertEqual(z(60).name, "a.example.org")

    def test_kaputte_zeile(self):
        self.assertEqual(auswertung.zertifikate(["443\t\t\t", "", "Unsinn"]), [])


class Verlauf(unittest.TestCase):
    def test_mittelwerte(self):
        a, s = Archiv(":memory:"), Server("A", "192.0.2.1")
        t = int(time.time()) // 300 * 300 - 3000
        for i, cpu in enumerate((10, 20, 60, 80)):
            a.merken(s, N(cpu=cpu, ram=1, platte=50, runter=0, hoch=0), t + i * 150)
        a.merken(s, N(cpu=None, ram=1, platte=50, runter=0, hoch=0), t)
        a.sichern()
        werte, _ = a.lesen(s, 7200)
        self.assertEqual([w for _t, w in werte["cpu"]], [15, 70])
        self.assertEqual(a.lesen(Server("B", "192.0.2.2"), 86400)[0]["cpu"], [])

    def test_kaputte_datei(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "x.db"
            p.write_text("keine Datenbank" * 100)
            Archiv(p).sichern()


class Meldungen(unittest.TestCase):
    def setUp(self):
        self.t, self.aus, self.weg, self.netz = 0, [], [], True
        self.m = Melder(lambda k, *_: self.aus.append(k), self.weg.append, lambda: self.netz, lambda: self.t)
        self.a, self.b = [N(server=Server(n, n), status="online", metriken=N(platte=50), system=N(fehler=[], zertifikate=[])) for n in "AB"]
        self.runde()

    def runde(self, t=0):
        self.t += t
        for x in (self.a, self.b):
            self.m.pruefen(x, [self.a, self.b])

    def test_ausfall_und_rueckkehr(self):
        self.a.status = "offline"
        self.runde(20)
        self.assertEqual(self.aus, [])
        self.runde(45)
        self.runde(45)
        self.assertEqual(self.aus, ["A-offline"])
        self.a.status = "online"
        self.runde(20)
        self.assertEqual((self.aus, self.weg), (["A-offline", "A-wieder"], ["A-offline"]))

    def test_alle_weg_dann_einer_zurueck(self):
        self.a.status = self.b.status = "offline"
        self.runde(20)
        self.runde(45)
        self.runde(45)
        self.assertEqual(self.aus, ["alle"])
        self.a.status = "online"
        self.runde(20)
        self.assertEqual((self.aus, self.weg), (["alle"], ["alle"]))
        self.runde(45)
        self.assertEqual(self.aus, ["alle", "B-offline"])

    def test_still_bei_neustart_und_ohne_netz(self):
        self.m.neustart_erwartet(self.a)
        self.a.status = "offline"
        self.runde(20)
        self.runde(100)
        self.netz = False
        self.runde(400)
        self.runde(100)
        self.assertEqual(self.aus, [])

    def test_beim_start_schon_so(self):
        self.setUp()
        m2 = Melder(lambda k, *_: self.aus.append(k), self.weg.append, uhr=lambda: self.t)
        self.a.status, self.b.system.fehler = "offline", ["x.service"]
        self.m = m2
        for _ in range(4):
            self.runde(60)
        self.assertEqual(self.aus, [])

    def test_probleme(self):
        self.a.system.fehler, self.a.metriken.platte = ["x.service"], 91
        self.runde(20)
        self.a.metriken.platte = 88          # noch kein Entwarnen
        self.runde(20)
        self.assertEqual((sorted(self.aus), self.weg), (["A-dienst-x.service", "A-platte-"], []))
        self.a.system.fehler, self.a.metriken.platte = [], 80
        self.runde(20)
        self.assertEqual(sorted(self.weg), ["A-dienst-x.service", "A-platte-"])


if __name__ == "__main__":
    unittest.main()
