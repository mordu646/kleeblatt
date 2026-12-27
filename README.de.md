<p align="center">
  <img src="data/bid.mordulab.Kleeblatt.svg" width="96" alt="Icon von Kleeblatt">
</p>

# Kleeblatt

**Kleeblatt** behält eine Handvoll Debian- und Ubuntu-Server im Blick, hält sie aktuell und sichert ihre Ordner. Es ist eine kleine GTK4/Libadwaita-App, die über ganz normales SSH arbeitet, ohne Agenten auf den Servern. Vier Server, vier Blätter.

🇬🇧 [English version](README.md) · 📖 [Wiki](https://wiki.mordulab.bid)

[![Geschrieben in: Python](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/python-de.svg)](https://github.com/mordu646/kleeblatt)
[![Lizenz: MIT](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/mit-de.svg)](LICENSE)
[![Buy Me a Coffee: mordu](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/buy-me-a-coffee.svg)](https://buymeacoffee.com/mordu)

> **Prototyp.** Getestet auf Fedora 45 mit Servern unter Ubuntu 24.04. Debian sollte genauso funktionieren, ist aber noch nicht erprobt.
> Für Updates und Neustarts wird dein SSH-Schlüssel so wertvoll wie ein root-Zugang. Lies bitte zuerst den Abschnitt [Sicherheit](#sicherheit).

<p align="center">
  <img src="docs/screenshots/de/overview.png" width="640" alt="Kleeblatt mit vier Servern samt CPU, RAM, Speicher und Hinweisen">
</p>

## Installation

Für Linux mit GTK 4 und Libadwaita ab 1.8. Unter Fedora:

```bash
sudo dnf install git python3-gobject python3-cairo gtk4 libadwaita openssh-clients
git clone https://github.com/mordu646/kleeblatt.git
cd kleeblatt
./install.sh
```

Das Skript legt die App in `~/.local` ab, ohne `sudo`. Öffne danach **Kleeblatt** im App-Menü.

- **Für Sicherungen** brauchst du zusätzlich `gnupg2`, für die Cloud auch `rclone`.
- **Nur anschauen?** `python3 -m kleeblatt --demo` startet im geklonten Ordner eine Demo, ohne Installation und ohne Server. Auch die Screenshots zeigen sie.

## Benutzung

1. Verbinde dich mit einem neuen Server einmal im Terminal und bestätige den Fingerabdruck. Das nimmt dir Kleeblatt absichtlich nicht ab. Du brauchst einen SSH-Schlüssel für den Server.
2. Klicke auf **+** und trage Name, Adresse und Benutzer ein. Hosts aus `~/.ssh/config` werden vorgeschlagen.
3. Klicke eine Karte an, um Details, Updates, Software und Dienste zu sehen.

Die Oberfläche gibt es auf Deutsch und Englisch, hell und dunkel. <kbd>F5</kbd> fragt neu ab, <kbd>F1</kbd> öffnet die eingebaute Anleitung.

| Funktion | Was sie macht |
|---|---|
| **Übersicht** | CPU, RAM, Speicher, Netzverkehr und Antwortzeit jedes Servers auf einer Karte |
| **Erreichbarkeit** | Zeigt, ob ein Server über LAN, WAN oder VPN erreicht wird und ob er selbst ins Internet kommt |
| **Updates** | Suchen, installieren und bei Bedarf auch solche, für die Pakete entfernt werden müssen. Eine Vorschau zeigt, was dazukommt oder wegfällt |
| **Sichere Upgrades** | Bricht die Verbindung ab, läuft `apt` auf dem Server weiter |
| **Aufräumen** | Entfernt nicht mehr benötigte Pakete und alte Downloads (`apt-get autoremove` und `clean`), ebenfalls mit Vorschau |
| **Neustart** | Mit Rückfrage. Erkennt ausstehende Neustarts und Kernel, die installiert, aber noch nicht aktiv sind |
| **Neue Ubuntu-Version** | Erscheint als Hinweis, wird nie installiert |
| **Software und Dienste** | Durchsuchbare Listen der Pakete und systemd-Dienste. Pakete sind getrennt nach selbst installiert, dazu nötig und vom System |
| **Verlauf** | Kurven für CPU, RAM, Netz und Speicher über 10 Minuten bis 30 Tage, aufgezeichnet auf deinem Gerät, solange Kleeblatt läuft |
| **Zertifikate** | Zeigt, wie lange die TLS-Zertifikate der Server noch gelten, und warnt drei Wochen vor dem Ablauf |
| **Benachrichtigungen** | Wenn ein Server verschwindet, ein Dienst ausfällt, der Speicher fast voll ist oder ein Zertifikat abläuft (solange Kleeblatt läuft, abschaltbar) |
| **Sicherung** | Packt ausgewählte Ordner, verschlüsselt sie mit deinem Passwort und lädt sie zu OneDrive, Google Drive oder in einen Ordner auf deinem Gerät. Mehrere Ziele möglich, je Server wählbar |
| **Wiederherstellung** | Spielt einzelne Ordner zurück, auch auf einen frisch aufgesetzten Server |
| **Mehrere Geräte** | Serverliste exportieren und importieren, ganz ohne Schlüssel |

<details>
<summary><b>Weitere Screenshots</b></summary>

| Server | Updates |
|---|---|
| ![Server](docs/screenshots/de/server.png) | ![Updates](docs/screenshots/de/updates.png) |
| **Software** | **Verlauf über 30 Tage** |
| ![Software](docs/screenshots/de/software.png) | ![Verlauf über 30 Tage](docs/screenshots/de/history.png) |
| **Sicherung** | **Sicherung im Hintergrund** |
| ![Sicherung](docs/screenshots/de/backup.png) | ![Sicherung im Hintergrund](docs/screenshots/de/background.png) |
| **Anleitung** | **Über** |
| ![Anleitung](docs/screenshots/de/guide.png) | ![Über](docs/screenshots/de/about.png) |

</details>

### Rechte auf den Servern

Anzeigen geht mit einem normalen Benutzer. Updates und Neustart brauchen `root` oder `sudo` ohne Passwort. Dafür auf dem Server `sudo visudo -f /etc/sudoers.d/kleeblatt` ausführen und diese Zeile eintragen, `BENUTZER` ersetzen:

```
BENUTZER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot
```

Für Sicherungen von Systemordnern hängst du an diese Zeile noch `, /usr/bin/tar` an.

### Sicherung

- **Format:** `.tar.gz.gpg`, AES-256. Verschlüsselt wird auf deinem Gerät, der Server bekommt keine Zugangsdaten zur Cloud. Jedes Archiv wird vor dem Hochladen einmal vollständig gelesen und geprüft.
- **Ohne Kleeblatt öffnen:** `gpg -d DATEI.tar.gz.gpg | tar -xz`
- **Passwort:** Ohne es sind die Archive wertlos. Bewahre es außerhalb dieses Geräts auf. Ein freiwilliger Hinweis liegt unverschlüsselt neben jedem Archiv.
- **Google Drive:** braucht eine [eigene Client-ID](https://rclone.org/drive/#making-your-own-client-id), weil Google den gemeinsamen Zugang von rclone abschaltet. OneDrive geht direkt.
- **Im Hintergrund:** Der Fortschritt steht unten im Fenster, die anderen Server bleiben bedienbar. Kleeblatt muss offen bleiben.
- **Große Ordner:** Dein Gerät braucht vorübergehend so viel freien Platz wie das Archiv. Reicht der Platz hier oder am Ziel vielleicht nicht, fragt Kleeblatt vorher.
- **Umfang:** nur die gewählten Ordner, kein ganzes System. Gesichert wird auf Knopfdruck, nicht nach Zeitplan.
- **Spielserver und Datenbanken** am besten vorher anhalten, sonst kann eine Datei mitten in einer Änderung gesichert werden.

### Updates

Führe im geklonten Ordner `git pull` und danach wieder `./install.sh` aus.

## Sicherheit

- Kleeblatt ruft das normale `ssh` auf. Schlüssel, Agent und `~/.ssh/config` gelten wie im Terminal, die App liest deine Schlüssel nie.
- Der Cloud-Zugang liegt in `~/.config/kleeblatt/rclone.conf`, nur für dich lesbar. Das Passwort der Archive liegt höchstens im GNOME-Schlüsselbund.
- Wer `apt-get` oder `tar` als root starten darf, kann damit praktisch alles auf dem Server. Mit der Zeile oben ist dein SSH-Schlüssel so wertvoll wie ein root-Zugang.
- Nach einem abgelehnten Schlüssel versucht es die App nicht von selbst weiter, damit `fail2ban` dich nicht sperrt.
- Alle Befehle, die auf den Servern laufen, stehen in [`kleeblatt/skripte.py`](kleeblatt/skripte.py).

## Entfernen

Im geklonten Ordner:

```bash
./uninstall.sh
```

Serverliste und Einstellungen in `~/.config/kleeblatt` und der Verlauf in `~/.local/state/kleeblatt` bleiben erhalten. Hast du auf einem Server die `sudo`-Zeile eingetragen, entferne sie dort mit `sudo rm /etc/sudoers.d/kleeblatt`.

## Hilfe bei Problemen

**Der Schlüssel wird abgelehnt.** Prüfe den Benutzer. In der Oracle Cloud heißt er oft `ubuntu`. Frage danach mit <kbd>F5</kbd> neu ab.

**Vulkan-Warnungen im Terminal.** Sie sind harmlos.

**Grafikfehler.** Starte die App mit `GSK_RENDERER=cairo ~/.local/bin/kleeblatt`.

**Etwas anderes?** Melde es gern als [Issue](https://github.com/mordu646/kleeblatt/issues), am besten mit der Ausgabe aus dem Terminal. Entferne vorher Serveradressen und Benutzernamen.

<details>
<summary><b>Für Entwickler</b></summary>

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

</details>

## Lizenz

[MIT](LICENSE) © mordu

---
by **mordu** · [wiki.mordulab.bid](https://wiki.mordulab.bid)
