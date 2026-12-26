"""Ordner eines Servers verschlüsselt sichern und wiederherstellen.

Der Weg: tar und gzip auf dem Server, durch die SSH-Verbindung auf dieses Gerät, hier mit gpg verschlüsselt, dann zum Ziel.
So braucht der Server weder Platz noch Zugangsdaten zur Cloud. Heraus kommt eine normale .tar.gz.gpg, die sich auch ohne
Kleeblatt öffnen lässt: gpg -d datei.tar.gz.gpg | tar -xz
"""
import gzip
import json
import os
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .auswertung import groesse
from .i18n import tr
from .pfade import SICHERUNG, ZWISCHENLAGER
from .verbindung import Fehler

ENDUNG = ".tar.gz.gpg"
HINWEIS_ENDUNG = ".hinweis.txt"     # liegt unverschlüsselt neben dem Archiv, damit er auch nach dem Verlust dieses Geräts hilft
MINDESTLAENGE = 10
ALT_NACH = 7            # Tage, bis die Karte an die nächste Sicherung erinnert
VORSCHLAEGE = ("/etc/pterodactyl", "/var/lib/pterodactyl", "/etc/letsencrypt", "/etc/nginx", "/var/www", "/srv", "/opt", "/home", "/root")
GESPERRT = ("/", "/proc", "/sys", "/dev", "/run")
STUECK = 1 << 20
RESERVE = 1 << 30       # so viel bleibt auf diesem Gerät immer frei

# Mit root lesen, wenn es geht. "sudo -l" reicht als Frage nicht: Es sagt auch dann ja, wenn sudo ein Passwort will.
_WURZEL = """w=; if [ "$(id -u)" -ne 0 ] && sudo -n /usr/bin/tar --version >/dev/null 2>&1; then w="sudo -n"; fi
"""


class Abbruch(Fehler):
    def __init__(self):
        super().__init__(tr("Abgebrochen."), "abbruch")


# --- Einstellungen ---
def schluessel(server):
    return f"{server.benutzer}@{server.adresse}:{server.port or ''}"


class Merkzettel:
    """Welche Ordner, welches Ziel, wann zuletzt. Passwörter stehen hier nie."""
    def __init__(self, pfad=SICHERUNG):
        self.pfad = pfad
        try:
            self.daten = json.loads(pfad.read_text())
        except (OSError, ValueError, AttributeError):
            self.daten = {}
        if "ziel" in self.daten:        # bis 0.5 gab es nur eins
            alt = self.daten.pop("ziel")
            self.daten.setdefault("ziele", [alt] if alt else [])

    def _sichern(self):
        if not self.pfad:
            return
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        neu = self.pfad.with_suffix(".neu")
        neu.write_text(json.dumps(self.daten, indent=2, ensure_ascii=False) + "\n")
        neu.replace(self.pfad)

    @property
    def ziele(self):
        """[{"art": "onedrive"}, {"art": "ordner", "pfad": …}]"""
        return list(self.daten.get("ziele", []))

    def ziel_dazu(self, z):
        if z not in self.ziele:
            self.daten["ziele"] = self.ziele + [z]
            self._sichern()

    def ziel_weg(self, z, server):
        """Wer dieses Ziel benutzt hat, muss neu wählen. Kleeblatt soll nicht von selbst woandershin sichern."""
        for s in server:
            if self.ziel(s) == z:
                self.daten.setdefault("ziel_von", {})[schluessel(s)] = ""
        self.daten["ziele"] = [x for x in self.ziele if x != z]
        self._sichern()

    def ziel(self, server):
        """Gewähltes Ziel des Servers, ohne eigene Wahl das erste, sonst None"""
        wahl = self.daten.get("ziel_von", {}).get(schluessel(server))
        if wahl is None:
            return next(iter(self.ziele), None)
        return next((z for z in self.ziele if z == wahl), None)

    def ziel_setzen(self, server, z):
        self.daten.setdefault("ziel_von", {})[schluessel(server)] = z
        self._sichern()

    @property
    def hinweis(self):
        return self.daten.get("hinweis") or ""

    @hinweis.setter
    def hinweis(self, t):
        self.daten["hinweis"] = t
        self._sichern()

    def ordner(self, server):
        return list(self.daten.get("ordner", {}).get(schluessel(server), []))

    def ordner_setzen(self, server, liste):
        self.daten.setdefault("ordner", {})[schluessel(server)] = liste
        self._sichern()

    def zuletzt(self, server):
        return self.daten.get("zuletzt", {}).get(schluessel(server))

    def gesichert(self, server, wann=None):
        self.daten.setdefault("zuletzt", {})[schluessel(server)] = int(wann or time.time())
        self._sichern()

    def tage_her(self, server):
        """Tage seit der letzten Sicherung, None ohne ausgewählte Ordner oder ohne Sicherung"""
        z = self.zuletzt(server)
        return int((time.time() - z) / 86400) if z and self.ordner(server) else None


def pfad_pruefen(text, vorhanden=()):
    """Ordnerpfad vom Benutzer, geputzt. ValueError mit einer Meldung, wenn er nicht taugt."""
    p = text.strip()
    if not p.startswith("/") or any(ord(z) < 32 for z in p) or ".." in p.split("/"):
        raise ValueError(tr("Bitte einen vollständigen Pfad eingeben, zum Beispiel /etc/nginx."))
    p = "/" + "/".join(t for t in p.split("/") if t not in ("", "."))
    if p in GESPERRT or p.startswith(tuple(g + "/" for g in GESPERRT[1:])):
        raise ValueError(tr("{} lässt sich nicht sinnvoll sichern. Bitte einzelne Ordner wählen.").format(p))
    for v in vorhanden:
        if p == v or p.startswith(v + "/"):
            raise ValueError(tr("{} ist schon in {} enthalten.").format(p, v))
    return p


def hinweis_putzen(text):
    """Eine Zeile ohne Steuerzeichen, auch weil der Hinweis vom Ziel und damit von außen kommen kann."""
    return " ".join("".join(z if z.isprintable() else " " for z in text).split())[:200]


def hinweis_pruefen(text, passwort):
    """Geputzter Hinweis, ValueError wenn er das Passwort verrät."""
    h = hinweis_putzen(text)
    if passwort and passwort.casefold().strip() in h.casefold():
        raise ValueError(tr("Der Hinweis enthält das Passwort. Er liegt unverschlüsselt bei den Sicherungen."))
    return h


# --- Befehle für den Server ---
def _namen(ordner):
    return " ".join(shlex.quote(o.lstrip("/")) for o in ordner)


def skript_vorschlaege():
    return "for o in " + " ".join(VORSCHLAEGE) + '; do [ -d "$o" ] && [ ! -L "$o" ] && echo "$o"; done; true\n'


def skript_groesse(ordner):
    """tar nach /dev/null liest die Dateien nicht, zählt aber ihre Größe."""
    return _WURZEL + f"$w /usr/bin/tar --create --file=/dev/null --totals --sparse --directory=/ -- {_namen(ordner)} 2>&1\necho \"@@rc $?\"\n"


def skript_packen(ordner):
    # Der Rückgabewert von tar geht über Kanal 4 an der Pipe vorbei. 1 heißt nur: Dateien haben sich beim Lesen geändert.
    return _WURZEL + f"""exec 3>&1
rc=$( {{ {{ $w /usr/bin/tar --create --file=- --sparse --checkpoint=1000 --checkpoint-action=echo=@@p%u --directory=/ -- {_namen(ordner)}; echo $? >&4; }} | nice gzip -c >&3; }} 4>&1 ) || exit 3
[ "$rc" = 1 ] && echo @@geaendert >&2
[ "$rc" -le 1 ]
"""


def gepackt(f):
    """Wie viele Bytes tar bisher gelesen hat, laut seiner letzten Meldung in der Fehlerausgabe. Eine Einheit sind 10 KiB."""
    n = os.fstat(f.fileno()).st_size
    m = re.findall(rb"@@p(\d+)\s", os.pread(f.fileno(), 4096, max(0, n - 4096)))
    return int(m[-1]) * 10240 if m else 0


def skript_frei():
    return "LC_ALL=C df -Pk / | awk 'NR == 2 { print $4 }'\n"


def befehl_auspacken(ordner, neben="", nicht=()):
    """Als Argument für ssh, weil über die Standardeingabe das Archiv kommt.

    Neben den Originalen (neben) werden die übrigen Ordner ausgeschlossen statt die gewünschten genannt: GNU tar 1.35 packt mit
    --one-top-level und Namen zusammen gar nichts aus und meldet trotzdem Erfolg.
    """
    if neben:
        was = " ".join([f"--one-top-level={shlex.quote(neben)}", "--anchored", "--no-wildcards", *(f"--exclude={shlex.quote(o)}" for o in nicht)])
    else:
        was = f"--directory=/ -- {_namen(ordner)}"
    s = _WURZEL + f"""[ "$(id -u)" -eq 0 ] || [ -n "$w" ] || {{ echo 'sudo: tar' >&2; exit 9; }}
umask 077
exec $w /usr/bin/tar --extract --verbose --gzip --file=- --preserve-permissions --keep-directory-symlink {was}
"""
    return "sh -c " + shlex.quote(s)


def _tar_fehler(text):
    t = text.lower()
    if "sudo:" in t or "permission denied" in t or "keine berechtigung" in t:
        return Fehler(tr("Dem Benutzer fehlt das Recht, diese Ordner zu lesen oder zu schreiben. In der sudo-Regel auf dem Server muss auch "
                         "/usr/bin/tar stehen, siehe Anleitung (F1) unter „Rechte auf den Servern“."), "sudo")
    zeilen = [z for z in text.strip().splitlines() if z.strip() and "@@" not in z and "exit" not in z.lower()]
    fehlt = [z for z in zeilen if "cannot stat" in z.lower()]
    if fehlt:
        return Fehler(tr("Ordner nicht gefunden: {}").format(", ".join("/" + z.split(": ")[1] for z in fehlt)))
    return Fehler(tr("tar meldet: {}").format(zeilen[-1]) if zeilen else tr("Die Verbindung ist abgerissen."))


# --- Ablauf ---
class Lauf:
    """Ein laufender Vorgang: meldet Fortschritt und lässt sich abbrechen."""
    def __init__(self, melden=lambda text, anteil: None):
        self.melden, self.stopp, self._prozesse, self._sperre = melden, threading.Event(), [], threading.Lock()
        self.schritt = ""                           # "Schritt 1 von 3"
        self.bestaetigen = lambda text: True        # Rückfrage an den Benutzer, wartet auf die Antwort

    def starten(self, *a, **k):
        with self._sperre:
            self.pruefen()
            p = subprocess.Popen(*a, **k)
            self._prozesse.append(p)
            return p

    def abbrechen(self):
        with self._sperre:
            self.stopp.set()
            for p in self._prozesse:
                if p.poll() is None:
                    p.kill()

    def pruefen(self):
        if self.stopp.is_set():
            raise Abbruch


def _gpg(lauf, passwort, *argumente, **k):
    heim = ZWISCHENLAGER / "gnupg"      # der eigene Schlüsselbund des Benutzers bleibt unberührt
    heim.mkdir(mode=0o700, parents=True, exist_ok=True)
    lesen, schreiben = os.pipe()        # nie als Argument, das könnte jeder Prozess auf dem Gerät mitlesen
    try:
        os.write(schreiben, passwort.encode() + b"\n")
        os.close(schreiben)
        return lauf.starten(["gpg", "--homedir", str(heim), "--batch", "--yes", "--no-options", "--quiet", "--no-symkey-cache", "--pinentry-mode", "loopback",
                             "--passphrase-fd", str(lesen), *argumente],
                            pass_fds=(lesen,), env={**os.environ, "LC_ALL": "C"}, **k)
    except FileNotFoundError:
        raise Fehler(tr("Auf diesem Gerät fehlt das Programm {}.").format("gpg")) from None
    finally:
        os.close(lesen)


def _pumpen(quelle, senke, lauf, zeigen):
    n, zuletzt = 0, 0
    while True:
        stueck = quelle.read1(STUECK) if hasattr(quelle, "read1") else quelle.read(STUECK)
        if not stueck:
            return n
        senke.write(stueck)
        n += len(stueck)
        if time.monotonic() - zuletzt > .3:
            zuletzt = time.monotonic()
            lauf.pruefen()
            zeigen(n)


@dataclass
class Inhalt:
    ordner: list = field(default_factory=list)      # oberste Einträge, wie sie gesichert wurden
    eintraege: dict = field(default_factory=dict)   # oberster Eintrag -> Zahl aller Einträge darunter
    dateien: int = 0
    bytes: int = 0
    verweise: list = field(default_factory=list)    # oberste Einträge, die nur symbolische Links sind


def lesen(datei, passwort, lauf):
    """Entschlüsselt das ganze Archiv einmal und prüft es dabei vollständig. Nichts davon landet auf der Platte."""
    lauf.melden(tr("Prüfe das Archiv …"), None)
    aus, gesamt = Inhalt(), Path(datei).stat().st_size
    with tempfile.TemporaryFile() as fehler, open(datei, "rb") as roh:
        p = _gpg(lauf, passwort, "--decrypt", stdin=roh, stdout=subprocess.PIPE, stderr=fehler)
        kaputt = None
        with p:
            try:
                with gzip.GzipFile(fileobj=p.stdout) as entpackt:
                    with tarfile.open(fileobj=entpackt, mode="r|") as t:
                        zuletzt = 0
                        for m in t:
                            t.members = []          # sonst merkt sich tarfile jeden Eintrag
                            oben = next((o for o in aus.ordner if m.name == o or m.name.startswith(o + "/")), None)
                            if oben is None:
                                oben = m.name
                                aus.ordner.append(oben)
                                if m.issym():
                                    aus.verweise.append("/" + m.name)
                            aus.eintraege[oben] = aus.eintraege.get(oben, 0) + 1
                            aus.dateien += m.isfile()
                            aus.bytes += m.size if m.isfile() else 0
                            if time.monotonic() - zuletzt > .3:
                                zuletzt = time.monotonic()
                                lauf.pruefen()
                                lauf.melden(tr("Prüfe das Archiv …"), min(1, os.lseek(roh.fileno(), 0, os.SEEK_CUR) / max(1, gesamt)))
                    while entpackt.read(STUECK):    # bis zum Ende lesen, erst dort stehen die Prüfsummen
                        pass
                while p.stdout.read(STUECK):
                    pass
            except (tarfile.TarError, EOFError, OSError, ValueError) as e:
                kaputt = e
                p.kill()
        lauf.pruefen()
        fehler.seek(0)
        text = fehler.read().decode(errors="replace").lower()
    if "bad session key" in text or "decryption failed: bad" in text or "no secret key" in text:
        raise Fehler(tr("Das Passwort passt nicht zu diesem Archiv."), "passwort")
    if kaputt or p.returncode:
        raise Fehler(tr("Das Archiv ist beschädigt oder unvollständig."))
    return aus


def archivname(server, wann=None):
    name = re.sub(r"[^\w.-]+", "_", server.name).strip("._-") or "Server"
    return f"{name}/{name}_{time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(wann))}{ENDUNG}"


def zeitpunkt(name):
    """Unixzeit aus dem Archivnamen, None bei fremden Dateien"""
    m = re.search(r"_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)" + re.escape(ENDUNG) + "$", name)
    try:
        return time.mktime(time.strptime(m[1], "%Y-%m-%d_%H-%M-%S")) if m else None
    except (ValueError, OverflowError):
        return None


def _zwischenlager():
    # Nicht /tmp: Das liegt auf vielen Systemen im Arbeitsspeicher.
    ZWISCHENLAGER.mkdir(mode=0o700, parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=ZWISCHENLAGER, prefix="lauf-")


def aufraeumen():
    """Reste löschen, falls Kleeblatt beim letzten Mal mitten in einer Sicherung beendet wurde."""
    for rest in ZWISCHENLAGER.glob("lauf-*"):
        if time.time() - rest.stat().st_mtime > 86400:
            shutil.rmtree(rest, ignore_errors=True)


@dataclass
class Ergebnis:
    name: str
    groesse: int
    inhalt: Inhalt
    geaendert: bool
    hinweis_fehlt: bool = False     # Archiv ist gespeichert, der Hinweis daneben nicht


def sichern(ssh, server, ordner, passwort, ziel, lauf, hinweis=""):
    if not ordner:
        raise Fehler(tr("Es ist noch kein Ordner ausgewählt."))
    lauf.melden(tr("Prüfe die Ordner …"), None)
    text = ssh.ausfuehren(server, skript_groesse(ordner), 300)
    rc = re.search(r"^@@rc (\d+)", text, re.M)
    if not rc or int(rc[1]) > 1:
        raise _tar_fehler(text)
    summe = re.search(r": (\d+) \(", text)
    roh, ungepackt = int(summe[1]) if summe else 0, groesse(int(summe[1])) if summe else "?"
    lauf.pruefen()

    with _zwischenlager() as ort:
        lauf.melden(tr("Frage den freien Platz ab …"), None)
        frei, hier = ziel.frei(), shutil.disk_usage(ort).free - RESERVE
        # Wie weit sich die Dateien packen lassen, zeigt sich erst dabei. Darum hier nur fragen und unten bei der Grenze aufhören.
        knapp = []
        if frei is not None and frei < roh:
            knapp.append(tr("Am Ziel ({}) sind nur {} frei.").format(tr(ziel.titel), groesse(frei)))
        if hier < roh:
            knapp.append(tr("Auf diesem Gerät sind nur {} für den Zwischenspeicher frei.").format(groesse(max(0, hier))))
        if knapp and not lauf.bestaetigen(tr("Die Ordner sind ungepackt {} groß.").format(ungepackt) + " " + " ".join(knapp) + "\n\n" + tr(
                "Gepackt werden sie kleiner, oft aber nicht viel. Reicht der Platz nicht, bricht Kleeblatt ab und lädt nichts hoch.")):
            raise Abbruch
        lauf.pruefen()

        def fortschritt(n):
            if frei is not None and n > frei:
                raise Fehler(tr("Am Ziel ist nicht genug Platz: mehr als {} nötig, {} frei.").format(groesse(n), groesse(frei)))
            if shutil.disk_usage(ort).free < RESERVE:       # frisch gefragt, andere Sicherungen können gleichzeitig laufen
                raise Fehler(tr("Auf diesem Gerät ist nicht genug Platz für den Zwischenspeicher."))
            lauf.melden(tr("Packe und verschlüssele: {} (ungepackt {})").format(groesse(n), ungepackt),
                        min(.99, gepackt(f_ssh) / roh) if roh else None)
        datei = Path(ort) / "archiv"
        lauf.schritt = tr("Schritt {} von 3").format(1)
        with open(datei, "wb") as aus, tempfile.TemporaryFile() as f_ssh, tempfile.TemporaryFile() as f_gpg:
            g = _gpg(lauf, passwort, "--symmetric", "--cipher-algo", "AES256", "--s2k-digest-algo", "SHA512", "--s2k-count", "65011712",
                     "--compress-algo", "none", stdin=subprocess.PIPE, stdout=aus, stderr=f_gpg)
            s = lauf.starten(ssh.befehl(server), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=f_ssh)
            pumpfehler = None
            try:
                s.stdin.write(skript_packen(ordner).encode())
                s.stdin.close()
                _pumpen(s.stdout, g.stdin, lauf, fortschritt)
                g.stdin.close()
            except (OSError, Fehler) as e:
                pumpfehler = e
            finally:
                if pumpfehler or lauf.stopp.is_set():
                    s.kill()
                    g.kill()
                for ende in (g.stdin, s.stdin, s.stdout):
                    try:
                        ende.close()
                    except OSError:     # der Prozess dahinter ist schon weg
                        pass
                rc_s, rc_g = s.wait(), g.wait()
            lauf.pruefen()
            f_ssh.seek(0), f_gpg.seek(0)
            meldung, von_gpg = f_ssh.read().decode(errors="replace"), f_gpg.read().decode(errors="replace").strip()
        if isinstance(pumpfehler, Fehler):
            raise pumpfehler
        if rc_g or pumpfehler:
            raise Fehler(tr("Verschlüsseln fehlgeschlagen: {}").format(von_gpg.splitlines()[-1] if von_gpg else pumpfehler or rc_g))
        if rc_s or "sudo:" in meldung:
            raise _tar_fehler(meldung)
        lauf.schritt = tr("Schritt {} von 3").format(2)
        inhalt = lesen(datei, passwort, lauf)
        fehlend = [o for o in ordner if o.lstrip("/") not in inhalt.ordner]
        if fehlend:
            raise Fehler(tr("Im Archiv fehlen: {}").format(", ".join(fehlend)))
        if inhalt.verweise:
            raise Fehler(tr("Das ist nur ein Verweis auf einen anderen Ort, bitte den echten Ordner wählen: {}").format(", ".join(inhalt.verweise)))
        n = datei.stat().st_size
        frei = ziel.frei()
        if frei is not None and frei < n:
            raise Fehler(tr("Am Ziel ist nicht genug Platz: {} nötig, {} frei.").format(groesse(n), groesse(frei)))
        name = archivname(server)
        lauf.schritt = tr("Schritt {} von 3").format(3)
        ziel.hochladen(datei, name, lauf)
        lauf.pruefen()
    fehlt = False
    if hinweis:
        try:
            ziel.hinweis_schreiben(name, hinweis)
        except Fehler:
            fehlt = True
    return Ergebnis(name, n, inhalt, "@@geaendert" in meldung, fehlt)


def wiederherstellen(ssh, server, datei, passwort, inhalt, ordner, neben, lauf):
    """Entpackt die gewählten Ordner auf dem Server. inhalt kommt aus lesen(), das Archiv ist also schon geprüft."""
    n = Path(datei).stat().st_size
    with tempfile.TemporaryFile() as f_ssh, tempfile.TemporaryFile() as f_gpg, tempfile.TemporaryFile() as f_aus, \
            open(datei, "rb") as roh:
        g = _gpg(lauf, passwort, "--decrypt", stdin=roh, stdout=subprocess.PIPE, stderr=f_gpg)
        s = lauf.starten(ssh.befehl(server, befehl_auspacken(ordner, neben, [o for o in inhalt.ordner if o not in ordner])),
                         stdin=subprocess.PIPE, stdout=f_aus, stderr=f_ssh)
        try:
            _pumpen(g.stdout, s.stdin, lauf, lambda k: lauf.melden(tr("Schreibe auf den Server …"), min(1, k / max(1, n))))
        except OSError:
            pass                    # tar auf dem Server hat aufgehört, sein Rückgabewert sagt, warum
        finally:
            g.stdout.close()
            try:
                s.stdin.close()
            except OSError:
                pass
            rc_s, rc_g = s.wait(), g.wait()
        f_ssh.seek(0)
        meldung = f_ssh.read().decode(errors="replace")
        f_aus.seek(0)
        ausgepackt = sum(1 for _z in f_aus)
    if rc_s:
        f = _tar_fehler(meldung)
        if f.art != "sudo":
            f = Fehler(f"{f} " + tr("Die Wiederherstellung ist unvollständig. Du kannst sie einfach noch einmal starten."))
        raise f
    if rc_g or ausgepackt < sum(inhalt.eintraege[o] for o in ordner):
        raise Fehler(tr("Die Wiederherstellung ist unvollständig. Du kannst sie einfach noch einmal starten."))


def holen(ziel, name, lauf, tun):
    """Lädt ein Archiv ins Zwischenlager und ruft tun(datei) auf."""
    with _zwischenlager() as ort:
        datei = Path(ort) / "archiv"
        ziel.herunterladen(name, datei, lauf)
        lauf.pruefen()
        return tun(datei)
