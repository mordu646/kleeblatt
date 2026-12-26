import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from kleeblatt import sicherung as s
from kleeblatt import ziele
from kleeblatt.verbindung import Fehler, Server


class Hier:
    """Statt über ssh laufen die Befehle in einer Shell auf diesem Gerät, mit einem Testordner als Wurzel."""
    def __init__(self, wurzel):
        self.wurzel = wurzel

    def _um(self, t):
        return t.replace("--directory=/", f"--directory={self.wurzel}").replace("sudo -n", "false").replace('[ -n "$w" ]', "true")

    def befehl(self, _server, kommando="sh -s"):
        return ["sh", "-s"] if kommando == "sh -s" else ["sh", "-c", self._um(kommando)]

    def ausfuehren(self, _server, skript, zeit=0):
        return subprocess.run(["sh", "-s"], input=self._um(skript), capture_output=True, text=True).stdout


class Pfade(unittest.TestCase):
    def test_putzen_und_ablehnen(self):
        self.assertEqual(s.pfad_pruefen(" /etc//nginx/ "), "/etc/nginx")
        for p in ("etc", "/", "/proc/1", "/a/../b", "/a\nb", "", "//"):
            with self.assertRaises(ValueError, msg=p):
                s.pfad_pruefen(p)
        with self.assertRaises(ValueError):
            s.pfad_pruefen("/etc/nginx", ["/etc"])
        self.assertEqual(s.pfad_pruefen("/etc2", ["/etc"]), "/etc2")

    def test_namen_werden_maskiert(self):
        self.assertIn("'a b;reboot'", s.skript_packen(["/a b;reboot"]))

    def test_archivname(self):
        n = s.archivname(Server("Mein/../Server ä", "h"), 1700000000)
        self.assertEqual(n.count("/"), 1)
        self.assertEqual(s.zeitpunkt(n), 1700000000)
        self.assertIsNone(s.zeitpunkt("a/b.tar.gz.gpg"))


class Ziele(unittest.TestCase):
    def test_umzug_und_wahl(self):
        a, b, eins, nas = Server("A", "a"), Server("B", "b"), {"art": "onedrive"}, {"art": "ordner", "pfad": "/nas"}
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "s.json"
            p.write_text('{"ziel": {"art": "onedrive"}, "ordner": {"@a:": ["/etc"]}, "hinweis": "h"}')
            m = s.Merkzettel(p)
            self.assertEqual((m.ziele, m.ziel(a), m.ordner(a), m.hinweis), ([eins], eins, ["/etc"], "h"))
            m.ziel_dazu(nas)
            m.ziel_dazu(dict(nas))
            m.ziel_setzen(a, nas)
            m = s.Merkzettel(p)
            self.assertEqual((m.ziele, m.ziel(a), m.ziel(b)), ([eins, nas], nas, eins))
            m.ziel_weg(eins, [a, b])
            self.assertEqual((m.ziel(a), m.ziel(b)), (nas, None))       # B wechselt nicht still zum NAS

    def test_neu(self):
        self.assertIsNone(s.Merkzettel(None).ziel(Server("A", "a")))


class Kreislauf(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ort = Path(t.name)
        alt = s.ZWISCHENLAGER
        s.ZWISCHENLAGER = self.ort / "lager"
        self.addCleanup(setattr, s, "ZWISCHENLAGER", alt)
        (self.ort / "alt/etc/x y").mkdir(parents=True)
        (self.ort / "alt/srv").mkdir()
        (self.ort / "alt/etc/x y/a").write_text("Inhalt")
        (self.ort / "alt/srv/b").write_text("b" * 100000)
        (self.ort / "neu").mkdir()
        (self.ort / "ziel").mkdir()
        self.server, self.ziel = Server("A", "a"), ziele.Ordner(self.ort / "ziel")

    def sichern(self, ordner=("/etc/x y", "/srv"), lauf=None):
        # skript_packen geht über die Standardeingabe, dafür die Wurzel hier austauschen
        echt = s.skript_packen
        s.skript_packen = lambda o: Hier(self.ort / "alt")._um(echt(o))
        try:
            return s.sichern(Hier(self.ort / "alt"), self.server, list(ordner), "geheim wort", self.ziel, lauf or s.Lauf(), "wie immer")
        finally:
            s.skript_packen = echt

    def test_hin_und_zurueck(self):
        self.sichern()
        a = self.ziel.liste()[0]
        self.assertAlmostEqual(a.zeit, time.time(), delta=60)
        datei = self.ort / "ziel/Kleeblatt" / a.name
        self.assertNotIn(b"Inhalt", datei.read_bytes())
        inhalt = s.lesen(datei, "geheim wort", s.Lauf())
        self.assertEqual((inhalt.ordner, inhalt.dateien), (["etc/x y", "srv"], 2))
        s.wiederherstellen(Hier(self.ort / "neu"), self.server, datei, "geheim wort", inhalt, ["etc/x y"], "", s.Lauf())
        self.assertEqual((self.ort / "neu/etc/x y/a").read_text(), "Inhalt")
        self.assertFalse((self.ort / "neu/srv").exists())
        s.wiederherstellen(Hier("/"), self.server, datei, "geheim wort", inhalt, ["srv"], str(self.ort / "daneben"), s.Lauf())
        self.assertEqual([p.name for p in (self.ort / "daneben").iterdir()], ["srv"])
        self.assertEqual((self.ort / "daneben/srv/b").stat().st_size, 100000)

    def test_hinweis(self):
        self.sichern()
        a = self.ziel.liste()
        self.assertEqual([(x.hinweis, self.ziel.hinweis_lesen(x.name)) for x in a], [(True, "wie immer")])
        self.assertEqual(ziele.hinweis_datei(self.ort / "gibtsnicht"), "")
        self.assertEqual(s.hinweis_pruefen(" a\nb\x1b ", "geheimwort"), "a b")
        with self.assertRaises(ValueError):
            s.hinweis_pruefen("es ist GeheimWort!", "geheimwort")

    def test_falsches_passwort_und_schaden(self):
        self.sichern()
        datei = self.ort / "ziel/Kleeblatt" / self.ziel.liste()[0].name
        with self.assertRaises(Fehler) as f:
            s.lesen(datei, "anders", s.Lauf())
        self.assertEqual(f.exception.art, "passwort")
        datei.write_bytes(datei.read_bytes()[:-40])
        with self.assertRaises(Fehler):
            s.lesen(datei, "geheim wort", s.Lauf())

    def test_prozent(self):
        with tempfile.TemporaryFile() as f:
            self.assertEqual(s.gepackt(f), 0)
            f.write(b"/usr/bin/tar: @@p1000\n/usr/bin/tar: @@p2000\n/usr/bin/tar: @@p30")
            f.flush()
            self.assertEqual(s.gepackt(f), 20_480_000)      # die halbe letzte Zeile zählt noch nicht
        self.assertIn("abgerissen", str(s._tar_fehler("/usr/bin/tar: @@p1000\n")))

    def test_platz_am_ziel(self):
        gefragt = []
        self.ziel.frei = lambda: 50
        lauf = s.Lauf()
        lauf.bestaetigen = lambda t: gefragt.append(t) or len(gefragt) > 1
        for art in ("abbruch", "sonst"):        # erst Nein, dann Ja: dann hört es an der Grenze auf
            with self.assertRaises(Fehler) as f:
                self.sichern(lauf=lauf)
            self.assertEqual(f.exception.art, art)
        self.assertEqual(self.ziel.liste(), [])

    def test_fehler_hinterlassen_nichts(self):
        with self.assertRaises(Fehler):
            self.sichern(["/gibtsnicht"])
        (self.ort / "alt/link").symlink_to("srv")
        with self.assertRaises(Fehler):
            self.sichern(["/link"])
        self.assertEqual(self.ziel.liste(), [])
        self.assertEqual(list((self.ort / "lager").glob("lauf-*")), [])


if __name__ == "__main__":
    unittest.main()
