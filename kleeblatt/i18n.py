"""Sprache und Einstellungen. Deutsch steht im Code, hier stehen die englischen Texte."""
import json
import os

from .pfade import EINSTELLUNGEN

EN = {
    # Status und Marken
    "Verbinde …": "Connecting …", "Online": "Online", "Nicht erreichbar": "Unreachable", "Problem": "Problem",
    "{} Update": "{} update", "{} Updates": "{} updates", ", {} Sicherheit": ", {} security",
    "Neustart nötig": "Restart needed", "{} Dienst fehlgeschlagen": "{} service failed",
    "{} Dienste fehlgeschlagen": "{} services failed", "Kein Ping ins Internet": "No ping to the internet",
    "Alles aktuell": "Up to date",
    # Serverseite
    "Übersicht": "Overview", "Updates": "Updates", "Software": "Software", "Dienste": "Services", "Speicher": "Storage",
    "Empfang ↓": "Download ↓", "Versand ↑": "Upload ↑", "System": "System", "CPU": "CPU", "RAM": "RAM",
    "Terminal öffnen": "Open terminal", "Bearbeiten …": "Edit …", "Entfernen …": "Remove …", "Menü": "Menu",
    "Server neu starten": "Restart server", "Neu abfragen": "Refresh", "Nicht geladen": "Not loaded",
    "Paket suchen": "Search packages", "Dienst suchen": "Search services",
    "Betriebssystem": "Operating system", "Kernel": "Kernel", "Laufzeit": "Uptime", "Last": "Load",
    "Verbindung zu diesem Gerät": "Connection to this device", "Internet vom Server aus": "Internet from the server",
    "Neustart": "Restart", "Fehlgeschlagene Dienste": "Failed services",
    "{} (1, 5, 15 Min.) bei {} Kernen": "{} (1, 5, 15 min) on {} cores", ", Swap {} von {}": ", swap {} of {}",
    "{} von {}": "{} of {}", "Über Zwischenserver": "Via jump host", "Nicht messbar, ping fehlt": "Not measurable, ping is missing",
    "Keine Antwort auf Ping": "No reply to ping", "Erreichbar, {} ms": "Reachable, {} ms", "Nicht nötig": "Not needed",
    "Keine": "None", "Aktiv": "Active", "Fehlgeschlagen": "Failed", "Inaktiv": "Inactive", "Startet": "Starting",
    "Update da": "Update", "Unvollständig": "Incomplete", "vor {} Min.": "{} min ago", "jetzt": "now",
    "Updates installieren": "Install updates", "Updates mit Paket-Entfernung": "Updates with package removal",
    "Nach Updates suchen": "Check for updates", "Neu starten …": "Restart …", "Sicherheit": "Security",
    "apt-get upgrade: entfernt keine Pakete": "apt-get upgrade: removes no packages",
    "apt-get full-upgrade: entfernt Pakete, wenn ein Update das verlangt":
        "apt-get full-upgrade: removes packages if an update requires it",
    "apt-get update: lädt die Paketlisten neu": "apt-get update: reloads the package lists",
    "Neue Hauptversion, kein normales Update. Kleeblatt installiert sie nicht. Vor dem Umstieg ein Backup machen "
    "und prüfen, ob deine Dienste die neue Version unterstützen.":
        "A new major release, not a normal update. Kleeblatt does not install it. Before switching, make a backup "
        "and check that your services support the new release.",
    "Ubuntu {} ist verfügbar": "Ubuntu {} is available",
    "Paketlisten zuletzt geladen vor {}.": "Package lists last loaded {} ago.",
    "Die Paketlisten wurden noch nie geladen.": "The package lists have never been loaded.",
    " Zurückgehalten: {}.": " Held back: {}.",
    "\nBeide Update-Knöpfe bleiben bei {}. Der mit Paket-Entfernung ist nur nötig, wenn nach "
    "„Updates installieren“ noch etwas offen bleibt.":
        "\nBoth update buttons stay on {}. The one with package removal is only needed if something is still "
        "open after “Install updates”.",
    "Alles installiert, keine Updates offen. ": "Everything is installed, no updates open. ",
    "Aufräumen …": "Clean up …", "Aufräumen": "Clean up", "Räumt auf …": "Cleaning up …", "„{}“ aufräumen?": "Clean up “{}”?",
    "apt-get autoremove und clean: entfernt nicht mehr benötigte Pakete und alte Downloads":
        "apt-get autoremove and clean: removes packages that are no longer needed and old downloads",
    "Der laufende Kernel würde entfernt. Bitte den Server zuerst neu starten.":
        "The running kernel would be removed. Please restart the server first.",
    "Es gibt nichts aufzuräumen.": "There is nothing to clean up.",
    "Nicht mehr benötigte Pakete ({}): {}": "Packages no longer needed ({}): {}",
    "Heruntergeladene Paketdateien: {}": "Downloaded package files: {}",
    "Alle": "All", "Selbst installiert": "Installed by you", "Dazu nötig": "Dependencies", "Vom System": "From the system",
    "10 Minuten": "10 minutes", "24 Stunden": "24 hours", "7 Tage": "7 days", "30 Tage": "30 days",
    "Speicher (vollstes Dateisystem)": "Storage (fullest file system)",
    "Aufgezeichnet wird nur, solange Kleeblatt läuft. Lücken sind Zeiten ohne Messung.":
        "Values are only recorded while Kleeblatt is running. Gaps are times without readings.",
    # Zertifikate
    "Zertifikate": "Certificates", "Zertifikat abgelaufen": "Certificate expired", "Zertifikat läuft ab": "Certificate expiring",
    "Auf den üblichen Web-Ports keine gefunden": "None found on the usual web ports",
    "{} ist abgelaufen": "{} has expired", "{}: noch {} Tage gültig": "{}: valid for {} more days",
    "{}: noch 1 Tag gültig": "{}: valid for 1 more day",
    # Benachrichtigungen
    "Benachrichtigungen": "Notifications", "{} ist nicht erreichbar": "{} is unreachable",
    "{} ist wieder erreichbar": "{} is reachable again", "Kein Server ist erreichbar": "No server is reachable",
    "Vielleicht liegt es am Netz dieses Geräts.": "It may be this device's network.",
    "Dienst auf {} fehlgeschlagen": "Service failed on {}", "Speicher auf {} fast voll": "Storage on {} almost full",
    "{} % belegt": "{} % used", "Zertifikat auf {}": "Certificate on {}",
    # Sicherung
    "Sicherungen": "Backups", "Sicherungen …": "Backups …", "Keiner": "None",
    "Details": "Details", "Schließen": "Close", "Schritt {} von 3": "Step {} of 3", "Antworten …": "Answer …", "Wartet auf deine Antwort": "Waiting for your answer",
    "„{}“ wiederherstellen": "Restore “{}”", "Aus dieser Sicherung wird gerade wiederhergestellt.": "A restore from this backup is in progress.",
    "Trotzdem schließen?": "Close anyway?", "Abbrechen und schließen": "Cancel and close", "Weiterlaufen lassen": "Keep running",
    "Das läuft noch: {}. Beim Schließen wird es abgebrochen, und es bleibt keine Sicherung zurück.":
        "Still running: {}. Closing cancels it, and no backup is left behind.",
    "Ziele": "Destinations", "Ziel hinzufügen …": "Add destination …", "Ziel entfernen": "Remove destination", "Bitte wählen": "Please choose",
    "Welches Ziel und welche Ordner ein Server benutzt, wählst du bei ihm unter „Sicherung“.":
        "You choose the destination and folders of each server on its page under “Backup”.",
    "{} frei": "{} free", "Freier Platz unbekannt": "Free space unknown",
    "Die Sicherungen dort bleiben liegen. Server, die hierhin gesichert haben, brauchen danach ein neues Ziel.":
        "The backups there stay. Servers that were backed up to it will need a new destination.",
    "Eine Sicherung läuft": "A backup is running", "Der Platz könnte nicht reichen": "There may not be enough space",
    "Trotzdem versuchen": "Try anyway", "Die Ordner sind ungepackt {} groß.": "The folders take up {} unpacked.",
    "Am Ziel ({}) sind nur {} frei.": "The destination ({}) only has {} free.",
    "Auf diesem Gerät sind nur {} für den Zwischenspeicher frei.": "This device only has {} free for the temporary copy.",
    "Gepackt werden sie kleiner, oft aber nicht viel. Reicht der Platz nicht, bricht Kleeblatt ab und lädt nichts hoch.":
        "Packing makes them smaller, but often not by much. If the space runs out, Kleeblatt stops and uploads nothing.",
    "Am Ziel ist nicht genug Platz: mehr als {} nötig, {} frei.": "Not enough space at the destination: more than {} needed, {} free.",
    "Auf diesem Gerät ist nicht genug Platz für den Zwischenspeicher.": "This device does not have enough space for the temporary copy.",
    "Achtung: Auf dem Server sind nur {} frei.": "Warning: the server only has {} free.",
    "Gilt für alle Server. Ein neues Passwort gilt nur für neue Sicherungen. Für ältere brauchst du weiter das alte.":
        "Applies to all servers. A new password only applies to new backups. Older ones still need the old one.",
    "Im Schlüsselbund dieses Geräts gespeichert": "Saved in this device's keyring",
    "Nicht gespeichert, wird bei jeder Sicherung abgefragt": "Not saved, asked for at every backup",
    "Passwort-Hinweis": "Password hint", "Hinweis": "Hint", "Hinweis (freiwillig)": "Hint (optional)", "Dein Hinweis": "Your hint",
    "Hilft dir später, dich zu erinnern. Er liegt unverschlüsselt bei den Sicherungen, jeder mit Zugang zum Ziel kann ihn lesen.":
        "Helps you remember later. It is stored unencrypted next to the backups, anyone with access to the destination can read it.",
    "Der Hinweis enthält das Passwort. Er liegt unverschlüsselt bei den Sicherungen.":
        "The hint contains the password. It is stored unencrypted next to the backups.",
    "Auch zu vorhandenen Sicherungen legen": "Also add to existing backups",
    "Nur zu denen, die noch keinen Hinweis haben. Ausschalten, falls sie ein anderes Passwort haben.":
        "Only to those without a hint. Turn off if they use a different password.",
    "Der Hinweis liegt nicht bei allen vorhandenen Sicherungen: {}": "The hint is not next to all existing backups: {}",
    "Hinweis gespeichert, zu {} vorhandenen Sicherungen gelegt.": "Hint saved and added to {} existing backups.",
    "Hinweis gespeichert.": "Hint saved.",
    "Hinweis entfernt. Bei vorhandenen Sicherungen bleibt er liegen.": "Hint removed. It stays next to existing backups.",
    "Der Passwort-Hinweis ließ sich nicht daneben ablegen.": "The password hint could not be stored next to it.",
    "Sicherung": "Backup", "Sicherung {} Tage alt": "Backup {} days old", "Jetzt sichern": "Back up now", "Ziel": "Destination",
    "Ändern …": "Change …", "Ordner": "Folders", "Gesichert wird alles darin, mit Eigentümern und Rechten.":
        "Everything inside is backed up, including owners and permissions.",
    "Vorhandene Sicherungen": "Existing backups", "Aus Datei …": "From file …",
    "Ein heruntergeladenes Archiv auf diesem Server wiederherstellen": "Restore a downloaded archive to this server",
    "Letzte Sicherung von diesem Gerät aus: {}.": "Last backup from this device: {}.",
    "Von diesem Gerät aus noch nie gesichert.": "Never backed up from this device.",
    "Kleeblatt sichert nur, wenn du auf den Knopf klickst.": "Kleeblatt only backs up when you click the button.",
    
    "Nicht mehr sichern": "Stop backing up", "Ordner hinzufügen, zum Beispiel /etc/nginx": "Add a folder, for example /etc/nginx",
    "Wähle zuerst ein Ziel.": "Choose a destination first.", "Lade …": "Loading …",
    "Noch keine Sicherung von diesem Server": "No backup of this server yet", "Von anderen Servern ({})": "From other servers ({})",
    "Zum Umziehen oder nach einer Neuinstallation unter anderem Namen": "For moving, or after a reinstall under another name",
    "Wiederherstellen …": "Restore …", "Wiederherstellen": "Restore", "Sicherung löschen": "Delete backup", "Sicherung löschen?": "Delete backup?",
    "{}, {}. Sie landet im Papierkorb des Ziels und belegt dort Platz, bis er geleert wird.":
        "{}, {}. It goes to the destination's trash and takes up space there until that is emptied.",
    "Löschen": "Delete", "Sicherung gelöscht.": "Backup deleted.",
    "In der Demo sind die Ziele fest eingestellt.": "The destinations are fixed in the demo.",
    "In der Demo gibt es nichts wiederherzustellen.": "There is nothing to restore in the demo.",
    "Unerwarteter Fehler: {}": "Unexpected error: {}", "Hat nicht geklappt": "That did not work", "OK": "OK",
    "„{}“ sichern": "Back up “{}”", "Sichert …": "Backing up …", "Stellt wieder her …": "Restoring …", "Sicherung fertig": "Backup finished",
    "{} Dateien ({}) sind als {} verschlüsselt gespeichert. Das Archiv wurde vorher vollständig geprüft.":
        "{} files ({}) are stored as {}, encrypted. The archive was fully verified first.",
    "Einige Dateien haben sich während der Sicherung geändert und können darin einen Zwischenstand haben. "
    "Für einen sauberen Stand die betroffenen Dienste oder Spielserver vorher anhalten.":
        "Some files changed during the backup and may be in an intermediate state. "
        "For a clean state, stop the affected services or game servers first.",
    "Wiederhergestellt": "Restored", "Alles liegt auf „{}“ unter {}.": "Everything is on “{}” in {}.",
    "Auf „{}“ zurückgespielt: {}. Starte die Dienste neu, die diese Ordner benutzen.":
        "Restored to “{}”: {}. Restart the services that use these folders.",
    "In einen neuen Ordner": "Into a new folder", "An den ursprünglichen Ort": "To the original location",
    "Überschreibt gleichnamige Dateien. Dateien, die nur auf dem Server liegen, bleiben. Dienste, die diese Ordner benutzen, vorher stoppen.":
        "Overwrites files of the same name. Files that only exist on the server stay. Stop services that use these folders first.",
    "Auf „{}“ wiederherstellen?": "Restore to “{}”?",
    "Sicherung: {}\n{} Dateien, entpackt {}. Das Archiv ist vollständig und unbeschädigt.":
        "Backup: {}\n{} files, {} unpacked. The archive is complete and undamaged.",
    "Beginne …": "Starting …", "Kleeblatt: Passwort der Sicherungen": "Kleeblatt: backup password",
    "Damit wird jede Sicherung verschlüsselt. Ohne dieses Passwort kommt niemand mehr an die Daten, auch du nicht. "
    "Bewahr es an einem Ort auf, den du auch ohne diesen Computer erreichst.":
        "Every backup is encrypted with it. Without this password nobody can get at the data, not even you. "
        "Keep it somewhere you can reach without this computer.",
    "Mit welchem Passwort wurde dieses Archiv verschlüsselt?": "Which password was this archive encrypted with?",
    "Passwort": "Password", "Passwort wiederholen": "Repeat password", "Passwort für Sicherungen": "Backup password", "Weiter": "Continue",
    "Im Schlüsselbund dieses Geräts merken": "Remember in this device's keyring",
    "Bitte mindestens {} Zeichen verwenden.": "Please use at least {} characters.",
    "Die beiden Eingaben sind verschieden.": "The two entries differ.",
    "Das Passwort ließ sich nicht im Schlüsselbund speichern.": "The password could not be saved in the keyring.",
    "Wohin sichern?": "Where to back up?", "Hochgeladen werden nur verschlüsselte Archive, in einen Ordner namens Kleeblatt.":
        "Only encrypted archives are uploaded, into a folder called Kleeblatt.",
    "{} verbinden": "Connect {}", "{} ist verbunden.": "{} is connected.", "Neu verbinden": "Reconnect", "Verbinden": "Connect",
    "Dieser Ort ist nicht als Ordner eingebunden.": "This location is not mounted as a folder.",
    "Zum Beispiel eine externe Platte oder eine eingebundene Netzwerkfreigabe": "For example an external disk or a mounted network share",
    "Anmeldung im Browser": "Sign in with the browser",
    "Braucht einmalig einen eigenen, kostenlosen Zugang bei Google (etwa 10 Minuten)": "Needs your own free Google access once (about 10 minutes)",
    "Für die Cloud fehlt rclone": "The cloud needs rclone",
    "Das Programm überträgt die Archive. Installiere es einmal im Terminal und öffne diesen Dialog danach neu:":
        "This program transfers the archives. Install it once in a terminal, then reopen this dialog:",
    "Unter Debian und Ubuntu: {}": "On Debian and Ubuntu: {}", "Kopieren": "Copy", "Kopiert.": "Copied.",
    "Eigener Zugang": "Your own access",
    "Google verlangt inzwischen, dass jeder einen eigenen Zugang anlegt. Die Anleitung von rclone führt Schritt für Schritt durch. "
    "Wichtig: die App dort am Ende veröffentlichen (Publish App), sonst läuft die Anmeldung nach 7 Tagen ab.":
        "Google now requires everyone to create their own access. The rclone guide walks you through it step by step. "
        "Important: publish the app at the end (Publish App), otherwise the sign-in expires after 7 days.",
    "Anleitung öffnen": "Open guide", "Kleeblatt bekommt damit nur Zugriff auf Dateien, die es selbst hochgeladen hat.":
        "Kleeblatt only gets access to files it uploaded itself.",
    "Client-ID": "Client ID", "Client-Schlüssel (Client Secret)": "Client secret", "Google Drive verbinden": "Connect Google Drive",
    "Bitte beide Werte eintragen. Die Client-ID endet auf .apps.googleusercontent.com.":
        "Please enter both values. The client ID ends in .apps.googleusercontent.com.",
    "Ordner auf diesem Gerät": "Folder on this device", "Google Drive": "Google Drive", "OneDrive": "OneDrive",
    "Abgebrochen.": "Cancelled.", "Bitte einen vollständigen Pfad eingeben, zum Beispiel /etc/nginx.": "Please enter a full path, for example /etc/nginx.",
    "{} lässt sich nicht sinnvoll sichern. Bitte einzelne Ordner wählen.": "{} cannot be backed up sensibly. Please choose individual folders.",
    "{} ist schon in {} enthalten.": "{} is already included in {}.",
    "Dem Benutzer fehlt das Recht, diese Ordner zu lesen oder zu schreiben. In der sudo-Regel auf dem Server muss auch "
    "/usr/bin/tar stehen, siehe Anleitung (F1) unter „Rechte auf den Servern“.":
        "The user is not allowed to read or write these folders. The sudo rule on the server must also contain "
        "/usr/bin/tar, see the guide (F1) under “Permissions on the servers”.",
    "Ordner nicht gefunden: {}": "Folder not found: {}", "tar meldet: {}": "tar reports: {}", "Die Verbindung ist abgerissen.": "The connection was lost.",
    "Auf diesem Gerät fehlt das Programm {}.": "The program {} is missing on this device.", "Prüfe das Archiv …": "Verifying the archive …",
    "Das Passwort passt nicht zu diesem Archiv.": "The password does not match this archive.",
    "Das Archiv ist beschädigt oder unvollständig.": "The archive is damaged or incomplete.",
    "Es ist noch kein Ordner ausgewählt.": "No folder selected yet.", "Prüfe die Ordner …": "Checking the folders …",
    "Packe und verschlüssele: {} (ungepackt {})": "Packing and encrypting: {} ({} unpacked)", "Verschlüsseln fehlgeschlagen: {}": "Encryption failed: {}",
    "Im Archiv fehlen: {}": "Missing from the archive: {}",
    "Das ist nur ein Verweis auf einen anderen Ort, bitte den echten Ordner wählen: {}":
        "This is only a link to another location, please choose the real folder: {}",
    "Frage den freien Platz ab …": "Checking free space …", "Am Ziel ist nicht genug Platz: {} nötig, {} frei.":
        "Not enough space at the destination: {} needed, {} free.",
    "Schreibe auf den Server …": "Writing to the server …",
    "Die Wiederherstellung ist unvollständig. Du kannst sie einfach noch einmal starten.": "The restore is incomplete. You can simply start it again.",
    "Der Zielordner ist nicht da: {}": "The destination folder is not there: {}", "Speichere am Ziel …": "Saving to the destination …",
    "Speichern am Ziel fehlgeschlagen: {}": "Saving to the destination failed: {}", "Hole das Archiv …": "Fetching the archive …",
    "Das Archiv lässt sich nicht holen: {}": "Could not fetch the archive: {}", "Löschen fehlgeschlagen: {}": "Deleting failed: {}",
    "Die Anmeldung beim Cloud-Speicher gilt nicht mehr. Bitte im Menü unter „Sicherungen“ neu verbinden.":
        "The cloud storage sign-in is no longer valid. Please reconnect in the menu under “Backups”.",
    "Der Cloud-Speicher ist voll.": "The cloud storage is full.",
    "Der Cloud-Speicher ist nicht erreichbar. Besteht eine Internetverbindung?": "The cloud storage is unreachable. Is there an internet connection?",
    "rclone meldet: {}": "rclone reports: {}", "Der Cloud-Speicher antwortet nicht rechtzeitig.": "The cloud storage did not answer in time.",
    "Lade hoch zu {} …": "Uploading to {} …", "Bitte im Browser anmelden und zustimmen …": "Please sign in and agree in the browser …",
    "Prüfe den Zugang …": "Checking access …",
    "Die Anmeldung hat geklappt, aber Microsoft gibt das OneDrive nicht frei ({}). Öffne einmal onedrive.com mit diesem "
    "Konto und verbinde dann neu.":
        "Sign-in worked, but Microsoft does not grant access to the OneDrive ({}). Open onedrive.com once with this "
        "account, then reconnect.",
    "Die Anmeldung hat geklappt, aber die Abfrage des OneDrive nicht: {}": "Sign-in worked, but querying the OneDrive did not: {}",
    "Gerade wird auf einen Server geschrieben. Bitte warten, bis das fertig ist.": "A server is being written to. Please wait until that is done.",
    # Fenster und Aktionen
    "Demo, keine echten Server": "Demo, no real servers", "Server hinzufügen": "Add server",
    "Alle neu abfragen": "Refresh all", "Noch keine Server": "No servers yet",
    "Trag deinen ersten Server ein. Kleeblatt meldet sich mit dem SSH-Schlüssel dieses Geräts an.":
        "Add your first server. Kleeblatt signs in with this device's SSH key.",
    "Bitte warten, bis der laufende Vorgang fertig ist.": "Please wait until the running task has finished.",
    "„{}“ entfernen?": "Remove “{}”?", "Entfernen": "Remove", "Abbrechen": "Cancel",
    "Der Eintrag verschwindet nur aus Kleeblatt. Am Server ändert sich nichts.":
        "The entry only disappears from Kleeblatt. Nothing changes on the server.",
    "Prüfe …": "Checking …", "Es gibt nichts zu installieren.": "There is nothing to install.",
    "Aktualisiert: {}": "Updated: {}", "Neu installiert: {}": "Newly installed: {}", "Entfernt: {}": "Removed: {}",
    "Dienste können dabei kurz neu starten.": "Services may restart briefly.", "{} auf „{}“?": "{} on “{}”?",
    "Installieren": "Install", "Installiert Updates …": "Installing updates …", "Sucht Updates …": "Checking for updates …",
    "Fertig.": "Done.", "apt meldet einen Fehler (Code {}). Details stehen im Protokoll.":
        "apt reported an error (code {}). See the log for details.",
    "„{}“ neu starten?": "Restart “{}”?", "Neu starten": "Restart", "Startet neu …": "Restarting …",
    "{} startet neu.": "{} is restarting.", "Alle Dienste auf dem Server sind für kurze Zeit nicht erreichbar.":
        "All services on the server will be unavailable for a short time.",
    "Läuft … Du kannst das Fenster schließen, der Vorgang geht weiter.": "Running … You can close this window, the task continues.",
    "Gerade ist kein Server bereit.": "No server is ready right now.",
    "Suche nach Updates abgeschlossen.": "Finished checking for updates.",
    "Suche nach Updates fehlgeschlagen bei: {}": "Checking for updates failed on: {}",
    # Menü
    "Server hinzufügen …": "Add server …", "Überall nach Updates suchen": "Check all for updates",
    "Serverliste exportieren …": "Export server list …", "Serverliste importieren …": "Import server list …",
    "Darstellung": "Appearance", "Automatisch": "Automatic", "Hell": "Light", "Dunkel": "Dark", "Sprache": "Language",
    "Tastenkürzel": "Keyboard shortcuts", "Anleitung": "Guide", "Über Kleeblatt": "About Kleeblatt",
    "Serverliste exportiert. Sie enthält Adressen, aber keine Schlüssel.": "Server list exported. It contains addresses, but no keys.",
    "Export fehlgeschlagen: {}": "Export failed: {}", "Import fehlgeschlagen: {}": "Import failed: {}",
    "Das ist keine Serverliste von Kleeblatt.": "This is not a Kleeblatt server list.",
    "{} Server übernommen, {} schon vorhanden.": "{} servers added, {} already there.",
    "In der Demo bleibt die Serverliste, wie sie ist.": "The server list cannot be changed in the demo.",
    "Zurück": "Back", "Allgemein": "General",
    # Über
    "Wofür ist das?": "What is it for?", "Gebaut mit": "Built with", "Lizenz": "License", "Impressum": "Imprint",
    "Systeminfo": "System info", "von mordu": "by mordu", "Kopieren": "Copy", "Kopiert.": "Copied.",
    "Vier Debianer, vier Blätter: Kleeblatt behält Server im Blick und hält sie aktuell. Ohne Agenten, ohne "
    "Webseite, nur mit SSH und den Schlüsseln dieses Geräts.":
        "Four Debian boxes, four leaves: Kleeblatt keeps an eye on servers and keeps them up to date. No agents, "
        "no web page, just SSH and this device's keys.",
    # Serverdialog
    "Server bearbeiten": "Edit server", "Speichern": "Save", "Name": "Name", "Benutzer": "User", "Port": "Port",
    "Adresse (Hostname, IP oder Host aus ~/.ssh/config)": "Address (hostname, IP or host from ~/.ssh/config)",
    "Leer lassen, dann gilt, was SSH auch im Terminal nimmt.": "Leave empty to use what SSH uses in the terminal.",
    "Pfad zum privaten Schlüssel": "Path to the private key", "Aus ~/.ssh/config": "From ~/.ssh/config",
    "Übernehmen": "Use", "Nichts": "Nothing", "Der Port muss eine Zahl sein.": "The port must be a number.",
    "Bitte einen Namen eingeben.": "Please enter a name.",
    "Die Adresse ist kein gültiger Hostname und keine IP.": "The address is not a valid hostname or IP.",
    "Der Benutzername enthält ungültige Zeichen.": "The user name contains invalid characters.",
    "Der Port muss zwischen 1 und 65535 liegen.": "The port must be between 1 and 65535.",
    # Fehler
    "Achtung: Der Server meldet sich mit einem anderen Host-Schlüssel als bisher. Kläre erst, warum, bevor du dich verbindest.":
        "Warning: the server presents a different host key than before. Find out why before you connect.",
    "Der Server ist diesem Gerät noch nicht bekannt. Verbinde dich einmal im Terminal und bestätige dort den "
    "Fingerabdruck. Danach auf Neu abfragen klicken.":
        "This device does not know the server yet. Connect once in the terminal and confirm the fingerprint there. Then click Refresh.",
    "Der Server lehnt den SSH-Schlüssel ab. Stimmen Benutzer und Schlüssel? Danach auf Neu abfragen klicken.":
        "The server rejects the SSH key. Are user and key correct? Then click Refresh.",
    "Dafür braucht der Benutzer sudo ohne Passwort. Wie das geht, steht in der Anleitung (F1) unter „Rechte auf den Servern“.":
        "The user needs sudo without a password for this. The guide (F1) explains how under “Permissions on the servers”.",
    "Der Server ist nicht erreichbar.": "The server is unreachable.", "Unbekannter Fehler.": "Unknown error.",
    "Kein Terminal gefunden.": "No terminal found.", "Der Server antwortet nicht rechtzeitig.": "The server did not answer in time.",
    "Die Verbindung ist abgerissen. Der Vorgang läuft auf dem Server wahrscheinlich weiter.":
        "The connection was lost. The task is probably still running on the server.",
    "In der Demo gibt es kein Terminal.": "There is no terminal in the demo.",
    "Antwort nicht verstanden: {}": "Could not understand the answer: {}", "Unbekannt": "Unknown",
    "Der Server hat unvollständig geantwortet.": "The server's answer was incomplete.",
    "Ein installiertes Update verlangt einen Neustart.": "An installed update requires a restart.",
    "Neuer Kernel {} ist installiert, aktiv ist noch {}.": "New kernel {} is installed, {} is still running.",
    "{} Tag, {} Std.": "{} day, {} h", "{} Tage, {} Std.": "{} days, {} h", "{} Std., {} Min.": "{} h, {} min", "{} Min.": "{} min",
}

FARBEN = ("auto", "hell", "dunkel")


def _laden():
    try:
        d = json.loads(EINSTELLUNGEN.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


_werte = _laden()


def sprache():
    s = _werte.get("sprache")
    if s in ("de", "en"):
        return s
    umgebung = next((os.environ[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(k)), "")
    return "de" if umgebung.lower().startswith("de") else "en"


def farbe():
    f = _werte.get("farbe")
    return f if f in FARBEN else "auto"


def melden():
    return _werte.get("melden") is not False


def merken(**neu):
    _werte.update(neu)
    EINSTELLUNGEN.parent.mkdir(parents=True, exist_ok=True)
    EINSTELLUNGEN.write_text(json.dumps(_werte, indent=2) + "\n")


def tr(s):
    return EN.get(s, s) if sprache() == "en" else s


def zahl(s):
    """Dezimalkomma im Deutschen."""
    return s.replace(".", ",") if sprache() == "de" else s
