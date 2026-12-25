import unittest

from kleeblatt import auswertung as a
from kleeblatt.demo import SERVER, Demo
from kleeblatt import skripte
from kleeblatt.verbindung import Server, deuten


def lauf(cpu, netz, zeit):
    return f"""@@cpu
cpu {cpu}
@@kerne
2
@@speicher
MemTotal: 1000 kB
MemAvailable: 250 kB
SwapTotal: 0 kB
SwapFree: 0 kB
@@last
0.10 0.20 0.30 1/2 3
@@laufzeit
{zeit} 1
@@route
ens3
@@netz
Inter-|
 face |
    lo: 999 0 0 0 0 0 0 0 999 0 0 0 0 0 0 0
  ens3:{netz} 0 0 0 0 0 0 0 {netz} 0 0 0 0 0 0 0
@@platten
/dev/sda1 ext4 1000 400 600 40% /
/dev/sda1 ext4 1000 400 600 40% /doppelt
/dev/sdb1 ext4 1000 900 100 90% /mnt/mit leerzeichen
@@fertig
"""


class Metriken(unittest.TestCase):
    def test_zwei_messungen(self):
        m1 = a.metriken(lauf("100 0 0 900 0 0 0 0 0 0", 1000, 10))
        self.assertIsNone(m1.cpu)
        m2 = a.metriken(lauf("150 0 0 950 0 0 0 0 0 0", 3000, 12), m1)
        self.assertEqual((m2.cpu, m2.runter, m2.hoch, m2.ram), (50, 1000, 1000, 75))
        self.assertEqual([p[0] for p in m2.platten], ["/", "/mnt/mit leerzeichen"])
        self.assertEqual(m2.platte, 90)

    def test_nach_neustart_keine_falschen_werte(self):
        m1 = a.metriken(lauf("100 0 0 900 0 0 0 0 0 0", 9000, 5000))
        self.assertIsNone(a.metriken(lauf("1 0 0 9 0 0 0 0 0 0", 10, 20), m1).cpu)

    def test_abgeschnitten(self):
        with self.assertRaises(ValueError):
            a.metriken("@@cpu\ncpu 1 2")


class System(unittest.TestCase):
    def text(self, laeuft, neu, extra=""):
        return f"@@os\nPRETTY_NAME=\"Debian\"\n@@kernel\n{laeuft}\nx86_64\n@@kernel_neu\n{neu}\n@@neustart\n@@fehler\n" \
               f"@@updates\nListing...\n{extra}\n@@gehalten\n@@listenalter\n@@internet\nnein\n@@fertig\n"

    def test_kernel(self):
        self.assertTrue(a.system(self.text("6.1.0-28-amd64", "6.1.0-28-amd64\n6.1.0-31-amd64")).neustart)
        self.assertFalse(a.system(self.text("6.1.0-31-amd64", "6.1.0-28-amd64\n6.1.0-31-amd64")).neustart)
        # Ein neuerer Kernel einer anderen Variante zählt nicht.
        self.assertFalse(a.system(self.text("6.1.0-28-cloud-amd64", "6.1.0-28-cloud-amd64\n6.1.0-31-amd64")).neustart)

    def test_neue_ubuntu_version(self):
        def release(version):
            return a.system(self.text("1", "1").replace("@@kernel\n", f'VERSION_ID="{version}"\n@@kernel\n').replace(
                "@@fehler", "@@release\nNew release '26.04.1 LTS' available.\n@@fehler")).release
        self.assertEqual(release("24.04"), "26.04.1 LTS")
        self.assertEqual(release("26.04"), "")
        self.assertEqual(a.system(self.text("1", "1")).release, "")

    def test_updates(self):
        s = a.system(self.text("1-amd64", "1-amd64", "zlib/stable 2 amd64 [upgradable from: 1]\n"
                               "openssl/stable,stable-security 3 amd64 [upgradable from: 2]"))
        self.assertEqual([(u.name, u.sicherheit) for u in s.updates], [("openssl", True), ("zlib", False)])
        self.assertEqual(s.internet, -1)

    def test_vorschau(self):
        self.assertEqual(a.vorschau("Inst a [1] (2 x)\nInst b (1 x)\nRemv c [1]\nConf a (2)"), (["a"], ["b"], ["c"]))


    def test_laufender_kernel(self):
        t = "Remv linux-image-6.8.0-151-generic [1]\n@@laeuft 6.8.0-{}-generic\n"
        self.assertTrue(a.laufender_kernel_faellt_weg(t.format(151)))
        self.assertFalse(a.laufender_kernel_faellt_weg(t.format(163)))

    def test_apt_cache(self):
        self.assertEqual(a.apt_cache("Remv c [1]\n@@cache 2048\n"), 2048 * 1024)
        self.assertEqual(a.apt_cache("@@cache 8"), 0)
        self.assertEqual(a.apt_cache("@@cache "), 0)


class Verbindung(unittest.TestCase):
    def test_keine_ssh_optionen_einschleusen(self):
        for adresse in ("-oProxyCommand=x", "a b", "", "a;b"):
            with self.assertRaises(ValueError):
                Server("x", adresse).pruefen()
        with self.assertRaises(ValueError):
            Server("x", "a", "-l").pruefen()
        for adresse in ("10.0.0.1", "fe80::1%eth0", "vm.example.org", "oracle_1"):
            Server("x", adresse).pruefen()

    def test_meldungen(self):
        self.assertEqual(deuten("Host key verification failed.").art, "hostkey")
        self.assertEqual(deuten("u@h: Permission denied (publickey).").art, "schluessel")
        self.assertEqual(deuten("sudo: a password is required").art, "sudo")


class DemoServer(unittest.TestCase):
    def test_demo_ist_lesbar(self):
        d = Demo()
        for s in SERVER[:3]:
            a.metriken(d.ausfuehren(s, skripte.METRIKEN))
            a.system(d.ausfuehren(s, skripte.SYSTEM))
            self.assertTrue(a.software(d.ausfuehren(s, skripte.SOFTWARE)))
            self.assertTrue(a.dienste(d.ausfuehren(s, skripte.DIENSTE)))


if __name__ == "__main__":
    unittest.main()
