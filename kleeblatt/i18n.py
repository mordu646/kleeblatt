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
