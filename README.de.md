<p align="center"><img src="data/bid.mordulab.Kleeblatt.svg" alt="Kleeblatt-Logo" width="128"></p>

# Kleeblatt

[English](README.md) | **Deutsch**

Eine Handvoll Debian- und Ubuntu-Server im Blick behalten und aktuell halten. Eine kleine GTK4/Libadwaita-App, die über ganz normales SSH arbeitet, ohne Agenten auf den Servern. Vier Server, vier Blätter.

## Funktionen

- **Übersicht**: CPU, RAM, Speicher, Netzverkehr und Antwortzeit jedes Servers auf einer Karte
- **Erreichbarkeit**: zeigt, ob ein Server über LAN, WAN oder VPN erreicht wird und ob er selbst ins Internet kommt
- **Updates**: suchen, installieren und bei Bedarf auch solche, für die Pakete entfernt werden müssen. Eine Vorschau zeigt, was dazukommt oder wegfällt
- **Sichere Upgrades**: Bricht die Verbindung ab, läuft `apt` auf dem Server weiter
- **Aufräumen**: entfernt nicht mehr benötigte Pakete und alte Downloads (`apt-get autoremove` und `clean`), ebenfalls mit Vorschau
- **Neustart**: mit Rückfrage. Erkennt ausstehende Neustarts und Kernel, die installiert, aber noch nicht aktiv sind
- **Neue Ubuntu-Version**: erscheint als Hinweis, wird nie installiert
- **Software und Dienste**: durchsuchbare Listen der Pakete und systemd-Dienste. Pakete sind getrennt nach selbst installiert, dazu nötig und vom System
- **Verlauf**: Kurven für CPU, RAM, Netz und Speicher über 10 Minuten bis 30 Tage, aufgezeichnet auf deinem Gerät, solange Kleeblatt läuft
- **Zertifikate**: zeigt, wie lange die TLS-Zertifikate der Server noch gelten, und warnt drei Wochen vor dem Ablauf
- **Benachrichtigungen**: wenn ein Server verschwindet, ein Dienst ausfällt, der Speicher fast voll ist oder ein Zertifikat abläuft (solange Kleeblatt läuft, abschaltbar)
- **Sicherung**: packt ausgewählte Ordner, verschlüsselt sie mit deinem Passwort und lädt sie zu OneDrive, Google Drive oder in einen Ordner auf deinem Gerät. Mehrere Ziele möglich, je Server wählbar
- **Wiederherstellung**: spielt einzelne Ordner zurück, auch auf einen frisch aufgesetzten Server
- **Mehrere Geräte**: Serverliste exportieren und importieren, ganz ohne Schlüssel
- Helle und dunkle Darstellung, deutsche und englische Oberfläche, eingebaute Anleitung (F1)

Getestet auf Fedora 45 mit Servern unter Ubuntu 24.04. Debian sollte genauso funktionieren, ist aber noch nicht erprobt.

## Screenshots

| Übersicht | Server |
|---|---|
| ![Übersicht](docs/screenshots/de/overview.png) | ![Server](docs/screenshots/de/server.png) |
| **Updates** | **Software** |
| ![Updates](docs/screenshots/de/updates.png) | ![Software](docs/screenshots/de/software.png) |
| **Verlauf über 30 Tage** | **Sicherung** |
| ![Verlauf](docs/screenshots/de/history.png) | ![Sicherung](docs/screenshots/de/backup.png) |
| ![Sicherung im Hintergrund](docs/screenshots/de/background.png) | |
| **Anleitung** | **Über** |
| ![Anleitung](docs/screenshots/de/guide.png) | ![Über](docs/screenshots/de/about.png) |

Die Bilder zeigen die Demo mit erfundenen Servern.

## Voraussetzungen

- Linux mit GTK 4 und Libadwaita ab 1.8
- `python3-gobject`, `python3-cairo` und der OpenSSH-Client
- Für Sicherungen `gnupg2`, für die Cloud zusätzlich `rclone`
- Server mit Debian oder Ubuntu, die du per SSH-Schlüssel erreichst

## Installation

```bash
git clone https://github.com/mordu646/kleeblatt.git
cd kleeblatt
./install.sh
```

Das Skript legt die App in `~/.local` ab, ohne `sudo`. Danach startest du sie über die App-Übersicht („Kleeblatt“).

Nur anschauen, ohne Installation und ohne Server: `python3 -m kleeblatt --demo`

Entfernen: `./uninstall.sh`

## Benutzung

1. Einen neuen Server einmal im Terminal verbinden und den Fingerabdruck bestätigen. Das nimmt dir Kleeblatt absichtlich nicht ab.
2. Auf **+** klicken und Name, Adresse und Benutzer eintragen. Hosts aus `~/.ssh/config` werden vorgeschlagen.
3. Eine Karte anklicken: Details, Updates, Software und Dienste.

## Rechte auf den Servern

Anzeigen geht mit einem normalen Benutzer. Updates und Neustart brauchen `root` oder `sudo` ohne Passwort. Dafür auf dem Server `sudo visudo -f /etc/sudoers.d/kleeblatt` ausführen und diese Zeile eintragen, `BENUTZER` ersetzen:

```
BENUTZER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot
```

Für Sicherungen von Systemordnern hängst du an diese Zeile noch `, /usr/bin/tar` an.

## Sicherung

- **Format:** `.tar.gz.gpg`, AES-256. Verschlüsselt wird auf deinem Gerät, der Server bekommt keine Zugangsdaten zur Cloud. Jedes Archiv wird vor dem Hochladen einmal vollständig gelesen und geprüft.
- **Ohne Kleeblatt öffnen:** `gpg -d DATEI.tar.gz.gpg | tar -xz`
- **Passwort:** Ohne es sind die Archive wertlos. Bewahre es außerhalb dieses Geräts auf. Ein freiwilliger Hinweis liegt unverschlüsselt neben jedem Archiv.
- **Google Drive:** braucht eine [eigene Client-ID](https://rclone.org/drive/#making-your-own-client-id), weil Google den gemeinsamen Zugang von rclone abschaltet. OneDrive geht direkt.
- **Im Hintergrund:** Der Fortschritt steht unten im Fenster, die anderen Server bleiben bedienbar. Kleeblatt muss offen bleiben.
- **Große Ordner:** Dein Gerät braucht vorübergehend so viel freien Platz wie das Archiv. Reicht der Platz hier oder am Ziel vielleicht nicht, fragt Kleeblatt vorher.
- **Umfang:** nur die gewählten Ordner, kein ganzes System. Gesichert wird auf Knopfdruck, nicht nach Zeitplan.
- **Spielserver und Datenbanken** am besten vorher anhalten, sonst kann eine Datei mitten in einer Änderung gesichert werden.

## Sicherheit

- Kleeblatt ruft das normale `ssh` auf. Schlüssel, Agent und `~/.ssh/config` gelten wie im Terminal, die App liest deine Schlüssel nie.
- Der Cloud-Zugang liegt in `~/.config/kleeblatt/rclone.conf`, nur für dich lesbar. Das Passwort der Archive liegt höchstens im GNOME-Schlüsselbund.
- Wer `apt-get` oder `tar` als root starten darf, kann damit praktisch alles auf dem Server. Mit der Zeile oben ist dein SSH-Schlüssel so wertvoll wie ein root-Zugang.
- Nach einem abgelehnten Schlüssel versucht es die App nicht von selbst weiter, damit `fail2ban` dich nicht sperrt.
- Alle Befehle, die auf den Servern laufen, stehen in [`kleeblatt/skripte.py`](kleeblatt/skripte.py).

## Fehlerbehebung

- **Schlüssel abgelehnt:** Stimmt der Benutzer? In der Oracle Cloud heißt er oft `ubuntu`.
- **Vulkan-Warnungen im Terminal:** harmlos.
- **Grafikfehler:** mit `GSK_RENDERER=cairo` starten.
- **Serverliste und Einstellungen liegen in** `~/.config/kleeblatt`, der Verlauf in `~/.local/state/kleeblatt`.

## Entwicklung

| Datei | Aufgabe |
|---|---|
| `skripte.py` | Befehle für die Server |
| `verbindung.py` | SSH, Serverliste, Fehlermeldungen |
| `auswertung.py` | Ausgaben in Zahlen und Listen übersetzen |
| `waechter.py` | regelmäßige Abfrage, ein Thread je Server |
| `archiv.py` | Verlauf der Messwerte (SQLite) |
| `melder.py` | wann es eine Benachrichtigung gibt |
| `herkunft.py` | Pakete vom System oder selbst installiert |
| `app.py`, `ansichten.py`, `bausteine.py`, `dialoge.py`, `menue.py` | Oberfläche |
| `i18n.py`, `hilfe.py` | Übersetzung und Anleitung |
| `sicherung.py`, `ziele.py`, `sicherungsseite.py` | Packen und Zurückspielen, Speicherziele, Oberfläche dazu |
| `demo.py` | erfundene Server |

Einen neuen Messwert ergänzen: Abschnitt `@@name` in `skripte.py` ausgeben, in `auswertung.py` lesen, in `ansichten.py` anzeigen. Tests: `python3 -m unittest discover -s tests`

## Autor

mordu – [wiki.mordulab.bid](https://wiki.mordulab.bid)

## Lizenz

MIT
