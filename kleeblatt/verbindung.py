"""SSH über das normale OpenSSH-Programm. Schlüssel, Agent und ~/.ssh/config gelten wie im Terminal."""
import ipaddress
import json
import os
import re
import socket
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .i18n import tr
from .pfade import SERVERLISTE

STEUERUNG = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache") / "kleeblatt"


class Fehler(Exception):
    """Mit einer Meldung, die man so anzeigen kann. art: offline, schluessel, hostkey, sudo oder sonst"""
    def __init__(self, text, art="sonst"):
        super().__init__(text)
        self.art = art


@dataclass
class Server:
    name: str
    adresse: str            # Hostname, IP oder ein Host aus ~/.ssh/config
    benutzer: str = ""
    port: int = 0           # 0 = wie in ~/.ssh/config, sonst 22
    schluessel: str = ""    # leer = Agent und Standardschlüssel

    def pruefen(self):
        if not self.name.strip():
            raise ValueError(tr("Bitte einen Namen eingeben."))
        # Ein führender Bindestrich würde von ssh als Option gelesen.
        if not re.fullmatch(r"[A-Za-z0-9_\[:][A-Za-z0-9_.:%\]-]*", self.adresse):
            raise ValueError(tr("Die Adresse ist kein gültiger Hostname und keine IP."))
        if self.benutzer and not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", self.benutzer):
            raise ValueError(tr("Der Benutzername enthält ungültige Zeichen."))
        if not 0 <= self.port <= 65535:
            raise ValueError(tr("Der Port muss zwischen 1 und 65535 liegen."))

    def ziel(self):
        a = []
        if self.port:
            a += ["-p", str(self.port)]
        if self.benutzer:
            a += ["-l", self.benutzer]
        if self.schluessel:
            a += ["-i", os.path.expanduser(self.schluessel), "-o", "IdentitiesOnly=yes"]
        return a + ["--", self.adresse]


def laden():
    try:
        return [Server(**s) for s in json.loads(SERVERLISTE.read_text())]
    except FileNotFoundError:
        return []


def als_text(liste):
    return json.dumps([asdict(s) for s in liste], indent=2, ensure_ascii=False) + "\n"


def aus_text(text):
    """Liest eine exportierte Liste. Sie kommt von außen, darum wird jeder Eintrag geprüft."""
    try:
        liste = [Server(**s) for s in json.loads(text)]
        if not all(isinstance(w, str) for s in liste for w in (s.name, s.adresse, s.benutzer, s.schluessel)) \
                or not all(type(s.port) is int for s in liste):
            raise TypeError
    except (ValueError, TypeError):
        raise ValueError(tr("Das ist keine Serverliste von Kleeblatt.")) from None
    for s in liste:
        s.pruefen()
    return liste


def speichern(liste):
    SERVERLISTE.parent.mkdir(parents=True, exist_ok=True)
    neu = SERVERLISTE.with_suffix(".neu")
    neu.write_text(als_text(liste))
    neu.replace(SERVERLISTE)


def config_hosts():
    """Hosts aus ~/.ssh/config als Vorschläge, ohne Muster."""
    try:
        text = (Path.home() / ".ssh" / "config").read_text()
    except OSError:
        return []
    return [h for z in re.findall(r"(?im)^\s*Host\s+(.+)$", text) for h in z.split() if not set(h) & set("*?!\"")]


def deuten(fehlertext):
    t = fehlertext.lower()
    if "remote host identification has changed" in t:
        return Fehler(tr("Achtung: Der Server meldet sich mit einem anderen Host-Schlüssel als bisher. "
                      "Kläre erst, warum, bevor du dich verbindest."), "hostkey")
    if "host key verification failed" in t:
        return Fehler(tr("Der Server ist diesem Gerät noch nicht bekannt. Verbinde dich einmal im Terminal "
                      "und bestätige dort den Fingerabdruck. Danach auf Neu abfragen klicken."), "hostkey")
    if "permission denied" in t:
        return Fehler(tr("Der Server lehnt den SSH-Schlüssel ab. Stimmen Benutzer und Schlüssel? "
                      "Danach auf Neu abfragen klicken."), "schluessel")
    if "sudo:" in t:
        return Fehler(tr("Dafür braucht der Benutzer sudo ohne Passwort. Wie das geht, steht in der Anleitung (F1) "
                      "unter „Rechte auf den Servern“."), "sudo")
    if any(x in t for x in ("timed out", "no route", "refused", "could not resolve", "unreachable", "closed by")):
        return Fehler(tr("Der Server ist nicht erreichbar."), "offline")
    zeilen = [z for z in fehlertext.strip().splitlines() if z.strip()]
    return Fehler(zeilen[-1] if zeilen else tr("Unbekannter Fehler."))


class SSH:
    demo = False

    def befehl(self, server, kommando="sh -s"):
        STEUERUNG.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Eine Verbindung bleibt offen und wird wiederverwendet, sonst meldet sich die App alle paar Sekunden neu an.
        return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6",
                "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3",
                "-o", "ControlMaster=auto", "-o", f"ControlPath={STEUERUNG}/%C", "-o", "ControlPersist=60",
                *server.ziel(), kommando]

    def ausfuehren(self, server, skript, zeit=40):
        try:
            p = subprocess.run(self.befehl(server), input=skript, capture_output=True, text=True,
                               errors="replace", timeout=zeit)
        except subprocess.TimeoutExpired:
            raise Fehler(tr("Der Server antwortet nicht rechtzeitig."), "offline") from None
        if p.returncode:
            raise deuten(p.stderr)
        return p.stdout

    def neustarten(self, server, skript):
        try:
            self.ausfuehren(server, skript, 20)
        except Fehler as f:
            # Beim Herunterfahren reißt die Verbindung ab. Das ist kein Fehler.
            if f.art != "offline":
                raise

    def verfolgen(self, server, skript, zeile):
        """Ruft zeile(text) für jede Ausgabezeile auf und liefert den Rückgabewert des Vorgangs."""
        p = subprocess.Popen(self.befehl(server), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors="replace")
        gestartet, ende, letzte = False, None, []
        with p:
            p.stdin.write(skript)
            p.stdin.close()
            for z in p.stdout:
                if z.startswith("@@ende "):
                    ende = int(z.split()[1])
                elif z.startswith("@@start"):
                    gestartet = True
                else:
                    letzte = letzte[-20:] + [z]
                    zeile(z)
        if not gestartet:
            raise deuten("".join(letzte))
        if ende is None:
            raise Fehler(tr("Die Verbindung ist abgerissen. Der Vorgang läuft auf dem Server wahrscheinlich weiter."),
                         "offline")
        if ende and any(z.startswith("sudo:") for z in letzte):
            raise deuten("".join(letzte))
        return ende

    def erreichbar(self, server):
        """(Antwortzeit in ms, "LAN" | "WAN" | "VPN") per TCP auf den SSH-Port, None bei ProxyJump."""
        g = subprocess.run(["ssh", "-G", *server.ziel()], capture_output=True, text=True, timeout=5)
        cfg = dict(z.split(" ", 1) for z in g.stdout.splitlines() if " " in z)
        if cfg.get("proxyjump", "none") != "none" or cfg.get("proxycommand", "none") != "none":
            return None
        start = time.monotonic()
        try:
            with socket.create_connection((cfg.get("hostname", server.adresse), int(cfg.get("port", 22))), 5) as s:
                ms = (time.monotonic() - start) * 1000
                ip = ipaddress.ip_address(s.getpeername()[0].split("%")[0])
        except OSError:
            raise Fehler(tr("Der Server ist nicht erreichbar."), "offline") from None
        if ip.version == 4 and ip in ipaddress.ip_network("100.64.0.0/10"):
            return ms, "VPN"
        return ms, "LAN" if ip.is_private else "WAN"

    def terminal(self, server):
        for t in (["ptyxis", "--new-window", "--"], ["gnome-terminal", "--"], ["xdg-terminal-exec"]):
            try:
                subprocess.Popen([*t, "ssh", *server.ziel()], start_new_session=True)
                return
            except FileNotFoundError:
                continue
        raise Fehler(tr("Kein Terminal gefunden."))
