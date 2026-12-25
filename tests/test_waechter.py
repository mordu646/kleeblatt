import threading
import time
import unittest
from unittest import mock

from kleeblatt import waechter
from kleeblatt.verbindung import Fehler, Server


class Anklopfen(unittest.TestCase):
    def versuche(self, art):
        zahl, erster = [], threading.Event()

        class Ssh:
            def erreichbar(self, server):
                zahl.append(1)
                erster.set()
                raise Fehler("nein", art)
        with mock.patch.object(waechter, "TAKT_OFFLINE", .02):
            b = waechter.Beobachter(Server("x", "x"), Ssh(), None)
            erster.wait(2)
            time.sleep(.3)
            vorher = len(zahl)
            b.auffrischen()
            time.sleep(.1)
            b.beenden()
        return vorher, len(zahl)

    def test_abgelehnter_schluessel_nur_ein_versuch(self):
        self.assertEqual(self.versuche("schluessel"), (1, 2))

    def test_offline_wird_weiter_versucht(self):
        self.assertGreater(self.versuche("offline")[0], 3)


if __name__ == "__main__":
    unittest.main()
