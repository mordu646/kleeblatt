# Kleeblatt

Kleiner Server-Manager für Debian-Systeme. Eine GNOME-App, die über SSH arbeitet, ohne Agenten auf den Servern.

> Prototyp 0.1.0. Anzeigen und Updates laufen auf echten Servern mit Ubuntu 24.04, Debian ist noch nicht erprobt. Der Neustart-Knopf ist bisher nur in der Demo erprobt.

![Übersicht](docs/bilder/uebersicht.png)

## Was es kann

- **Übersicht:** CPU, RAM, Speicher, Netzverkehr und Antwortzeit aller Server, dazu offene Updates, nötige Neustarts und fehlgeschlagene Dienste.
- **Verbindung:** zeigt, ob der Server über LAN, WAN oder VPN erreicht wird, und ob er selbst ins Internet kommt.
- **Updates:** suchen und installieren, auf Wunsch auch solche, für die Pakete entfernt werden müssen (`apt-get full-upgrade`). Vor dem Installieren zeigt eine Vorschau, was neu dazukommt oder entfernt wird.
- **Neue Ubuntu-Version:** wird als Hinweis angezeigt, aber nie installiert.
- **Neustart:** mit Rückfrage. Kleeblatt erkennt auch, wenn ein neuer Kernel installiert, aber noch nicht aktiv ist.
- **Software und Dienste:** durchsuchbare Listen.

## Ausprobieren

Ohne Installation und ohne echte Server:

```bash
python3 -m kleeblatt --demo
```

Installieren, nur für den eigenen Benutzer:

```bash
./install.sh
```

Gebraucht werden `python3-gobject`, `python3-cairo`, `gtk4` und `libadwaita`. Entfernen geht mit `./uninstall.sh`.

## Server eintragen

Name und Adresse reichen, wenn SSH im Terminal schon ohne weitere Angaben klappt. Hosts aus `~/.ssh/config` schlägt der Dialog vor. Einen neuen Server einmal im Terminal verbinden und den Fingerabdruck bestätigen, das nimmt Kleeblatt dir absichtlich nicht ab.

Die Liste liegt in `~/.config/kleeblatt/server.json`. Darin stehen Adressen, aber keine Schlüssel und keine Passwörter.

## Rechte auf den Servern

Anzeigen geht mit einem normalen Benutzer. Updates und Neustart brauchen `root` oder `sudo` ohne Passwort. Auf Oracle-Cloud-Systemen ist das für den Standardbenutzer oft schon eingerichtet. Sonst auf dem Server mit `sudo visudo -f /etc/sudoers.d/kleeblatt` eintragen, `BENUTZER` ersetzen:

```
BENUTZER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot
```

Wer `apt-get` als root starten darf, kann damit praktisch alles auf dem Server. Der SSH-Schlüssel ist dann so wertvoll wie ein root-Zugang.

## Wie es arbeitet

- Die App ruft das normale `ssh` auf. Schlüssel, Agent und `~/.ssh/config` gelten wie im Terminal.
- Alle Befehle, die auf den Servern laufen, stehen in [`kleeblatt/skripte.py`](kleeblatt/skripte.py).
- Lehnt ein Server den Schlüssel ab, versucht Kleeblatt es erst nach „Neu abfragen“ wieder, damit `fail2ban` das Gerät nicht sperrt.
- Metriken kommen alle 5 Sekunden, der Systemzustand alle 15 Minuten. Überwacht wird nur, solange die App läuft.
- Ein laufendes Upgrade ist von der Verbindung abgekoppelt. Bricht SSH ab, läuft `apt` auf dem Server weiter.
- Geänderte Konfigurationsdateien bleiben beim Upgrade erhalten.
- Für den Internet-Test pingt jeder Server alle 15 Minuten `deb.debian.org`.

| Datei | Aufgabe |
|---|---|
| `skripte.py` | Befehle für die Server |
| `verbindung.py` | SSH, Serverliste, Fehlermeldungen |
| `auswertung.py` | Ausgaben in Zahlen und Listen übersetzen |
| `waechter.py` | regelmäßige Abfrage, ein Thread je Server |
| `ansichten.py`, `bausteine.py`, `dialoge.py`, `app.py` | Oberfläche |
| `demo.py` | erfundene Server |

Einen neuen Messwert ergänzen: Abschnitt `@@name` in `skripte.py` ausgeben, in `auswertung.py` lesen, in `ansichten.py` anzeigen.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Lizenz

MIT
