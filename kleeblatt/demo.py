"""Vier erfundene Server für `kleeblatt --demo`. Hier wird nichts verbunden und nichts ausgeführt."""
import math
import random
import time

from . import sicherung, skripte
from .i18n import tr
from .verbindung import Fehler, Server
from .ziele import Archivdatei

SERVER = [
    Server("Debian-VM", "192.0.2.10"),
    Server("Oracle 1", "198.51.100.11"),
    Server("Oracle 2", "198.51.100.12"),
    Server("Oracle 3", "198.51.100.13"),
]

UPDATES = [
    "openssl/stable-security 3.5.4-1~deb13u2 amd64 [upgradable from: 3.5.4-1~deb13u1]",
    "libssl3t64/stable-security 3.5.4-1~deb13u2 amd64 [upgradable from: 3.5.4-1~deb13u1]",
    "curl/stable 8.14.1-2+deb13u3 amd64 [upgradable from: 8.14.1-2+deb13u2]",
    "tzdata/stable 2026c-0+deb13u1 all [upgradable from: 2026b-0+deb13u1]",
]
PAKETE = [("bash", "5.2.37-2", 7300, "GNU Bourne Again SHell"), ("curl", "8.14.1-2+deb13u2", 500, "command line tool for transferring data"),
          ("openssh-server", "1:10.0p1-7", 2000, "secure shell (SSH) server"), ("openssl", "3.5.4-1~deb13u1", 2400, "Secure Sockets Layer toolkit"),
          ("nginx", "1.26.3-3", 1300, "small, powerful, scalable web/proxy server"), ("tzdata", "2026b-0+deb13u1", 3100, "time zone and daylight-saving time data"),
          ("systemd", "257.9-1~deb13u1", 11800, "system and service manager"),
          ("docker-ce", "5:29.1.3-1", 92000, "Docker: the open-source application container engine"),
          ("containerd.io", "2.2.0-1", 98000, "open and reliable container runtime"),
          ("certbot", "4.0.0-2", 130, "automatically configure HTTPS using Let's Encrypt"),
          ("python3-acme", "4.0.0-2", 270, "ACME protocol library for Python 3"),
          ("nginx-common", "1.26.3-3", 390, "small, powerful, scalable web/proxy server - common files"),
          ("coreutils", "9.7-3", 18000, "GNU core utilities"), ("sudo", "1.9.16p2-3", 6700, "Provide limited super user privileges to specific users")]
BRAUCHT = {"nginx": "nginx-common", "certbot": "python3-acme", "docker-ce": "containerd.io"}



def ablauf(n):
    """Ablaufdatum wie von openssl, bei einem Server demnächst"""
    return time.strftime("%b %d %H:%M:%S %Y", time.gmtime(time.time() + 86400 * (62.5, 9.5, 48.5)[n]))


class Demo:
    demo = True

    def __init__(self):
        self.start = time.time() - 86400 * 23
        self.zaehler = {}
        self.updates = {"Debian-VM": UPDATES[:], "Oracle 1": UPDATES[2:], "Oracle 2": [], "Oracle 3": []}
        self.neustart = {"Oracle 2"}
        self.sauber = set()

    def _da(self, server):
        if server.name == "Oracle 3":
            time.sleep(.3)
            raise Fehler(tr("Der Server ist nicht erreichbar."), "offline")

    def ausfuehren(self, server, skript, zeit=40):
        self._da(server)
        n = [s.name for s in SERVER].index(server.name) if server in SERVER else 1
        if skript == skripte.METRIKEN:
            return self._metriken(server.name, n)
        if skript == skripte.SYSTEM:
            kernel = "6.12.57+deb13-amd64" if n == 0 else "6.12.57+deb13-cloud-arm64"
            return "\n".join([
                "@@os", 'PRETTY_NAME="Ubuntu 24.04.5 LTS"' if n == 2 else 'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"', "@@kernel", kernel, "x86_64" if n == 0 else "aarch64",
                "@@kernel_neu", kernel, "@@neustart", *(["ja"] if server.name in self.neustart else []),
                "@@release", *(["New release '26.04.1 LTS' available."] if n == 2 else []),
                "@@fehler", *(["certbot.service"] if n == 1 else []), "@@updates", *self.updates.get(server.name, []),
                "@@gehalten", "@@zertifikate",
                *([f"8080\tnotAfter={ablauf(n)} GMT\tsubject=CN=node{n + 1}.example.org\t"] if n < 3 else []), "@@listenalter", "5400", "@@internet", f"{4 + 5 * n}.3", "@@fertig"])
        if skript == skripte.SOFTWARE:
            wichtig = ("bash", "systemd", "tzdata", "coreutils", "openssl", "curl", "sudo")
            return "\n".join(["@@pakete", *(f"ii \t{a}\t{b}\t{c}\t{d}\t{'required' if a in wichtig else 'optional'}\t\t"
                                           f"{BRAUCHT.get(a, '')}\t" for a, b, c, d in PAKETE),
                              "@@manuell", "nginx", "docker-ce", "certbot", "openssh-server", "@@erststart", "@@verlauf", "@@fertig"])
        if skript == skripte.DIENSTE:
            return ("ssh.service loaded active running OpenBSD Secure Shell server\n"
                    "nginx.service loaded active running A high performance web server\n"
                    "cron.service loaded active running Regular background program processing daemon\n"
                    + ("certbot.service loaded failed failed Certbot\n" if n == 1 else ""))
        if skript == skripte.VORSCHAU["aufraeumen"]:
            return "" if server.name in self.sauber else "Remv linux-image-6.12.48+deb13-amd64 [6.12.48-1]\nRemv libfuse2t64 [2.9.9-9]\n@@cache 184320\n"
        if skript == sicherung.skript_vorschlaege():
            return "/etc/letsencrypt\n/etc/nginx\n/var/www\n/srv\n/home\n"
        if skript in skripte.VORSCHAU.values():
            return "\n".join(f"Inst {u.split('/')[0]} [alt] (neu)" for u in self.updates.get(server.name, []))
        return ""

    def _metriken(self, name, n):
        t = time.time()
        z = self.zaehler.setdefault(name, dict(t=t - 5, ges=1000, frei=900, rx=10**9, tx=10**8))
        dt, z["t"] = t - z["t"], t
        last = min(.95, max(.02, .12 + .1 * n + .1 * math.sin(t / 25 + n) + random.uniform(-.05, .05)))
        z["ges"] += int(dt * 100000)
        z["frei"] += int(dt * 100000 * (1 - last))
        z["rx"] += int(dt * random.uniform(2e4, 9e5) * (n + 1))
        z["tx"] += int(dt * random.uniform(1e4, 2e5) * (n + 1))
        ram = 8 * 1024**2 if n == 0 else 24 * 1024**2
        frei = int(ram * (.55 - .18 * n + .02 * math.sin(t / 60)))
        voll = [41, 93, 58][min(n, 2)]
        return "\n".join([
            "@@cpu", f"cpu {z['ges'] - z['frei']} 0 0 {z['frei']} 0 0 0 0 0 0", "@@kerne", "4", "@@speicher",
            f"MemTotal: {ram} kB", f"MemAvailable: {frei} kB", "SwapTotal: 0 kB", "SwapFree: 0 kB",
            "@@last", f"{last * 4:.2f} {last * 3.6:.2f} {last * 3.2:.2f} 1/200 4242", "@@laufzeit", f"{t - self.start:.2f} 0",
            "@@route", "ens3", "@@netz", "a", "b", f"ens3: {z['rx']} 0 0 0 0 0 0 0 {z['tx']} 0 0 0 0 0 0 0",
            "@@platten", f"/dev/sda1 ext4 48000000 {480000 * voll} 1 {voll}% /", "@@fertig"])

    def verfolgen(self, server, skript, zeile):
        self._da(server)
        zeile("Demo: Es wird nichts wirklich installiert.\n")
        if skript == skripte.aktion("aufraeumen"):
            time.sleep(.8)
            self.sauber.add(server.name)
        offen = [] if skript in (skripte.aktion("listen"), skripte.aktion("aufraeumen")) else self.updates.get(server.name, [])
        for u in offen[:]:
            time.sleep(.4)
            zeile(f"Setting up {u.split('/')[0]} ...\n")
        if offen:
            self.updates[server.name] = []
        return 0

    def neustarten(self, server, skript):
        self._da(server)
        self.neustart.discard(server.name)

    def erreichbar(self, server):
        self._da(server)
        return (.6, "LAN") if server.name == "Debian-VM" else (random.uniform(14, 19), "WAN")

    def terminal(self, server):
        raise Fehler(tr("In der Demo gibt es kein Terminal."))


class DemoZiel:
    def __init__(self, titel, voll=True):
        self.titel = titel
        jetzt = time.time()
        self.archive = [Archivdatei(sicherung.archivname(SERVER[n], jetzt - t * 86400), g, jetzt - t * 86400)
                        for n, t, g in ((0, 9.2, 412_300_000), (0, 38.1, 398_700_000), (1, 21.4, 96_100_000)) if voll]

    def liste(self):
        return sorted(self.archive, key=lambda a: a.zeit, reverse=True)

    def frei(self):
        return 3_900_000_000 if self.titel == "OneDrive" else 812_000_000_000

    def loeschen(self, name):
        self.archive = [a for a in self.archive if a.name != name]


def demo_sichern(ssh, server, ordner, passwort, ziel, lauf, hinweis=""):
    for nr, schritt in enumerate((tr("Packe und verschlüssele: {} (ungepackt {})").format("208 MB", "893 MB"), tr("Prüfe das Archiv …"),
                    tr("Lade hoch zu {} …").format(ziel.titel)), 1):
        lauf.schritt = tr("Schritt {} von 3").format(nr)
        for i in range(10):
            lauf.pruefen()
            lauf.melden(schritt, i / 10)
            time.sleep(.12)
    a = Archivdatei(sicherung.archivname(server), 415_800_000, time.time())
    ziel.archive.append(a)
    return sicherung.Ergebnis(a.name, a.groesse, sicherung.Inhalt([o.lstrip("/") for o in ordner], {}, 3184, 936_000_000), False)
