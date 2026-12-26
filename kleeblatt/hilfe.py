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
    ("Zertifikate",
     "Kleeblatt fragt auf dem Server die üblichen Web-Ports ab und zeigt, wie lange das ausgelieferte TLS-Zertifikat noch gilt. "
     "Ab drei Wochen vor dem Ablauf warnt es. Let's Encrypt erneuert normalerweise schon 30 Tage vorher, "
     "eine Warnung heißt also: Die Erneuerung klappt nicht.\n\n"
     "Liefert ein Webserver mehrere Seiten aus, siehst du nur das Standardzertifikat."),
    ("Verlauf und Benachrichtigungen",
     "Die Kurven reichen bis zu 30 Tage zurück. Aufgezeichnet wird auf diesem Gerät und nur, solange Kleeblatt läuft.\n\n"
     "Kleeblatt meldet sich, wenn ein Server verschwindet, ein Dienst ausfällt, der Speicher zu 90 % voll ist oder ein "
     "Zertifikat abläuft. Was beim Start schon so war, steht nur auf der Karte. Abschalten kannst du das im Menü."),
    ("Woher kommt ein Paket?",
     "• Selbst installiert: von dir oder einem Installationsskript ausdrücklich gewünscht\n"
     "• Dazu nötig: kam als Abhängigkeit davon mit\n"
     "• Vom System: war von Anfang an da oder gehört zu den Grundpaketen\n\n"
     "apt speichert das nicht genau so, Kleeblatt schließt es aus mehreren Hinweisen. Einzelne Pakete können falsch einsortiert sein, "
     "vor allem auf Servern, die älter als ein Jahr sind."),
    ("Sicherung und Wiederherstellung",
     "Im Menü unter „Sicherungen“ legst du Ziele an: Ordner auf diesem Gerät, OneDrive oder Google Drive. Beim Server wählst du unter „Sicherung“ eins davon und die Ordner. "
     "Kleeblatt packt die Ordner auf dem Server, verschlüsselt sie auf diesem Gerät (AES-256), prüft das Archiv und lädt es hoch. "
     "Der Server bekommt keine Zugangsdaten zur Cloud.\n\n"
     "Dafür muss auf diesem Gerät kurz so viel Platz frei sein, wie das Archiv groß ist. Reicht er hier oder am Ziel vielleicht nicht, fragt Kleeblatt vorher. Sicherungen laufen im Hintergrund, den Fortschritt siehst du unten im Fenster. Der betroffene Server ist so lange für Updates und Neustart gesperrt, die anderen kannst du weiter bedienen. Kleeblatt muss dabei offen bleiben. Solange eine Sicherung läuft, geht das Gerät nicht von selbst in Bereitschaft. Zuklappen solltest du es trotzdem nicht. Für die Cloud brauchst du außerdem rclone.\n\n"
     "Der Passwort-Hinweis liegt unverschlüsselt neben jedem Archiv, damit du ihn auch ohne dieses Gerät findest.\n\n"
     "Spielserver und Datenbanken am besten vorher anhalten, sonst kann eine Datei mitten in einer Änderung gesichert werden."),
    ("Wenn ein Server verloren ist",
     "1. Neuen Server aufsetzen und in Kleeblatt eintragen\n"
     "2. Die Programme installieren, die die Ordner benutzen, und ihre Dienste stoppen\n"
     "3. Unter „Sicherung“ das Archiv wählen, auch unter „Von anderen Servern“, und an den ursprünglichen Ort wiederherstellen\n"
     "4. Dienste starten\n\n"
     "Gesichert sind nur die Ordner, keine Programme und kein ganzes System.\n\n"
     "Ohne Kleeblatt geht es auch, die Archive sind normale Linux-Dateien:\n\ngpg -d DATEI.tar.gz.gpg | tar -xz"),
    ("Rechte auf den Servern",
     "Anzeigen geht mit einem normalen Benutzer. Updates und Neustart brauchen root oder sudo ohne Passwort. "
     "Dafür auf dem Server ausführen:\n\nsudo visudo -f /etc/sudoers.d/kleeblatt\n\n"
     f"und diese Zeile eintragen, BENUTZER ersetzen:\n\n{REGEL}\n\n"
     "Für Sicherungen von Systemordnern hängst du an diese Zeile noch an:\n\n, /usr/bin/tar\n\n"
     "Wer apt-get oder tar als root starten darf, kann damit praktisch alles auf dem Server. "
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
     "~/.config/kleeblatt/sicherung.json – Ordner und Ziel der Sicherungen\n"
     "~/.config/kleeblatt/rclone.conf – Zugang zum Cloud-Speicher, geheim halten\n"
     "~/.local/state/kleeblatt/verlauf.db – Verlauf der Messwerte, höchstens 90 Tage\n"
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
    ("Certificates",
     "Kleeblatt checks the usual web ports on the server and shows how long the TLS certificate in use is still valid. "
     "It warns from three weeks before expiry. Let's Encrypt normally renews 30 days ahead, "
     "so a warning means that the renewal is not working.\n\n"
     "If a web server hosts several sites, you only see the default certificate."),
    ("History and notifications",
     "The charts go back up to 30 days. Values are recorded on this device and only while Kleeblatt is running.\n\n"
     "Kleeblatt notifies you when a server disappears, a service fails, storage is 90 % full or a certificate is expiring. "
     "Anything that was already the case at startup is only shown on the card. You can turn this off in the menu."),
    ("Where does a package come from?",
     "• Installed by you: explicitly requested by you or an install script\n"
     "• Dependencies: came along with those\n"
     "• From the system: there from the start or part of the base packages\n\n"
     "apt does not store it quite like this, Kleeblatt infers it from several hints. Single packages can be sorted wrongly, "
     "especially on servers older than a year."),
    ("Backup and restore",
     "In the menu under “Backups” you add destinations: folders on this device, OneDrive or Google Drive. On the server's page under “Backup” you pick one of them and the folders. "
     "Kleeblatt packs the folders on the server, encrypts them on this device (AES-256), verifies the archive and uploads it. "
     "The server never gets your cloud credentials.\n\n"
     "This device briefly needs as much free space as the archive takes. If space may run out here or at the destination, Kleeblatt asks first. Backups run in the background, with progress shown at the bottom of the window. Updates and restarts are locked for that server meanwhile, the others stay usable. Kleeblatt has to stay open. While a backup is running, the device does not go to sleep on its own. Still, do not close the lid. The cloud also needs rclone.\n\n"
     "The password hint is stored unencrypted next to every archive, so you can find it without this device.\n\n"
     "Best stop game servers and databases first, otherwise a file may be saved in the middle of a change."),
    ("If a server is lost",
     "1. Set up a new server and add it to Kleeblatt\n"
     "2. Install the programs that use the folders and stop their services\n"
     "3. Under “Backup” pick the archive, also under “From other servers”, and restore it to the original location\n"
     "4. Start the services\n\n"
     "Only the folders are backed up, not programs or a whole system.\n\n"
     "It also works without Kleeblatt, the archives are ordinary Linux files:\n\ngpg -d FILE.tar.gz.gpg | tar -xz"),
    ("Permissions on the servers",
     "Viewing works with a normal user. Updates and restarts need root or sudo without a password. "
     "To set that up, run this on the server:\n\nsudo visudo -f /etc/sudoers.d/kleeblatt\n\n"
     f"and add this line, replacing USER:\n\n{REGEL.replace('BENUTZER', 'USER')}\n\n"
     "To back up system folders, append this to that line:\n\n, /usr/bin/tar\n\n"
     "Anyone who may run apt-get or tar as root can do practically anything on the server. "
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
     "~/.config/kleeblatt/sicherung.json – backup folders and destination\n"
     "~/.config/kleeblatt/rclone.conf – cloud storage access, keep it secret\n"
     "~/.local/state/kleeblatt/verlauf.db – history of readings, 90 days at most\n"
     "~/.ssh/ – your keys, Kleeblatt leaves them entirely to the ssh program"),
]


def kapitel():
    return EN if sprache() == "en" else DE
