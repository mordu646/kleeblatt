"""Texte der Anleitung (DE/EN)."""
from .i18n import sprache

REGEL = "BENUTZER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot"

DE = [
    ("Wofür ist Kleeblatt?",
     "Kleeblatt zeigt dir, wie es deinen Servern geht, und hält sie aktuell. Es arbeitet über SSH mit den Schlüsseln "
     "dieses Geräts. Auf den Servern wird nichts installiert.\n\n"
     "Gedacht ist es für Debian und Ubuntu. Überwacht wird nur, solange die App läuft."),
    ("Schnellstart",
     "1. Einmal im Terminal mit dem Server verbinden und den Fingerabdruck bestätigen\n"
     "2. In Kleeblatt auf + klicken (Strg+N)\n"
     "3. Name, Adresse und Benutzer eintragen, dann speichern\n"
     "4. Karte anklicken: Details, Updates, Software und Dienste"),
    ("Übersicht lesen",
     "• Grüner Punkt: Der Server antwortet\n"
     "• Gelber Punkt: Er ist da, aber die Anmeldung klappt nicht\n"
     "• Roter Punkt: Er ist nicht erreichbar\n\n"
     "Balken werden ab 80 % gelb und ab 92 % rot. „Speicher“ zeigt das vollste Dateisystem.\n\n"
     "LAN, WAN oder VPN sagt, über welchen Weg dieses Gerät den Server erreicht."),
    ("Updates",
     "• Nach Updates suchen: lädt die Paketlisten neu\n"
     "• Updates installieren: der Normalfall, entfernt keine Pakete\n"
     "• Updates mit Paket-Entfernung: nur nötig, wenn danach noch etwas offen bleibt\n\n"
     "Vor dem Installieren siehst du, was neu dazukommt oder entfernt wird. Bricht die Verbindung ab, "
     "läuft apt auf dem Server weiter. Deine geänderten Konfigurationsdateien bleiben erhalten.\n\n"
     "Aufräumen entfernt Pakete, die nichts mehr braucht, zum Beispiel alte Kernel, und löscht heruntergeladene "
     "Paketdateien (apt-get autoremove und clean). Auch hier siehst du vorher, was wegfällt.\n\n"
     "Eine neue Ubuntu-Version zeigt Kleeblatt nur an und installiert sie nie."),
    ("Neustart",
     "Kleeblatt meldet, wenn ein Update einen Neustart verlangt oder ein neuer Kernel noch nicht aktiv ist. "
     "Vor dem Neustart fragt es nach. Danach ist der Server für kurze Zeit rot."),
    ("Rechte auf den Servern",
     "Anzeigen geht mit einem normalen Benutzer. Updates und Neustart brauchen root oder sudo ohne Passwort. "
     "Dafür auf dem Server ausführen:\n\nsudo visudo -f /etc/sudoers.d/kleeblatt\n\n"
     f"und diese Zeile eintragen, BENUTZER ersetzen:\n\n{REGEL}\n\n"
     "Wer apt-get als root starten darf, kann damit praktisch alles auf dem Server. "
     "Pass auf den SSH-Schlüssel also gut auf."),
    ("Mehrere Geräte",
     "Im Menü kannst du die Serverliste exportieren und auf einem anderen Gerät importieren. "
     "Sie enthält Adressen und Benutzer, aber keine Schlüssel. Jedes Gerät braucht seinen eigenen Schlüssel auf den Servern."),
    ("Tipps und Fehlerbehebung",
     "• Schlüssel abgelehnt: Stimmt der Benutzer? Auf Oracle-VMs heißt er oft ubuntu\n"
     "• Nach einer Ablehnung wartet Kleeblatt auf „Neu abfragen“ (F5), damit fail2ban dich nicht sperrt\n"
     "• Server unbekannt: einmal im Terminal verbinden\n"
     "• Vulkan-Warnungen beim Start im Terminal sind harmlos\n"
     "• Grafikfehler: mit GSK_RENDERER=cairo starten"),
    ("Dateien und Pfade",
     "~/.config/kleeblatt/server.json – Serverliste\n"
     "~/.config/kleeblatt/einstellungen.json – Sprache und Darstellung\n"
     "~/.ssh/ – deine Schlüssel, Kleeblatt überlässt sie ganz dem ssh-Programm"),
]

EN = [
    ("What is Kleeblatt for?",
     "Kleeblatt shows how your servers are doing and keeps them up to date. It works over SSH with this device's keys. "
     "Nothing gets installed on the servers.\n\n"
     "It is made for Debian and Ubuntu. Monitoring only happens while the app is running."),
    ("Quick start",
     "1. Connect to the server once in the terminal and confirm the fingerprint\n"
     "2. Click + in Kleeblatt (Ctrl+N)\n"
     "3. Enter name, address and user, then save\n"
     "4. Click the card: details, updates, software and services"),
    ("Reading the overview",
     "• Green dot: the server answers\n"
     "• Yellow dot: it is there, but signing in fails\n"
     "• Red dot: it is unreachable\n\n"
     "Bars turn yellow at 80 % and red at 92 %. “Storage” shows the fullest file system.\n\n"
     "LAN, WAN or VPN tells you which route this device takes to the server."),
    ("Updates",
     "• Check for updates: reloads the package lists\n"
     "• Install updates: the normal case, removes no packages\n"
     "• Updates with package removal: only needed if something is still open afterwards\n\n"
     "Before installing you see what gets added or removed. If the connection drops, "
     "apt keeps running on the server. Your changed configuration files are kept.\n\n"
     "Clean up removes packages nothing needs any more, such as old kernels, and deletes downloaded package files "
     "(apt-get autoremove and clean). Here too you see beforehand what goes.\n\n"
     "Kleeblatt only points out a new Ubuntu release and never installs it."),
    ("Restart",
     "Kleeblatt tells you when an update requires a restart or a new kernel is not active yet. "
     "It asks before restarting. The server will then be red for a short time."),
    ("Permissions on the servers",
     "Viewing works with a normal user. Updates and restarts need root or sudo without a password. "
     "To set that up, run this on the server:\n\nsudo visudo -f /etc/sudoers.d/kleeblatt\n\n"
     f"and add this line, replacing USER:\n\n{REGEL.replace('BENUTZER', 'USER')}\n\n"
     "Anyone who may run apt-get as root can do practically anything on the server. "
     "So take good care of the SSH key."),
    ("Several devices",
     "The menu lets you export the server list and import it on another device. "
     "It contains addresses and users, but no keys. Each device needs its own key on the servers."),
    ("Tips and troubleshooting",
     "• Key rejected: is the user correct? On Oracle VMs it is often ubuntu\n"
     "• After a rejection Kleeblatt waits for “Refresh” (F5), so fail2ban does not lock you out\n"
     "• Unknown server: connect once in the terminal\n"
     "• Vulkan warnings when starting from a terminal are harmless\n"
     "• Rendering glitches: start with GSK_RENDERER=cairo"),
    ("Files and paths",
     "~/.config/kleeblatt/server.json – server list\n"
     "~/.config/kleeblatt/einstellungen.json – language and appearance\n"
     "~/.ssh/ – your keys, Kleeblatt leaves them entirely to the ssh program"),
]


def kapitel():
    return EN if sprache() == "en" else DE
