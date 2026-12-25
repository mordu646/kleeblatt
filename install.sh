#!/usr/bin/bash
# Kleeblatt nur für den eigenen Benutzer installieren, ohne sudo. Entfernen: ./uninstall.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
python3 -c 'import gi; gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1"); from gi.repository import Adw; import cairo' 2>/dev/null || {
    echo "Es fehlt etwas. Bitte ausführen: sudo dnf install python3-gobject python3-cairo gtk4 libadwaita"; exit 1; }
daten="${XDG_DATA_HOME:-$HOME/.local/share}"
install -d "$daten/kleeblatt/kleeblatt" "$HOME/.local/bin"
install -m 644 kleeblatt/*.py "$daten/kleeblatt/kleeblatt/"
install -Dm 644 data/bid.mordulab.Kleeblatt.svg "$daten/icons/hicolor/scalable/apps/bid.mordulab.Kleeblatt.svg"
# Ohne neuen Zeitstempel bemerkt die laufende GNOME-Sitzung das Symbol nicht und zeigt einen Platzhalter.
touch "$daten/icons/hicolor"
install -d "$daten/applications"
sed "s|^Exec=.*|Exec=$HOME/.local/bin/kleeblatt|" data/bid.mordulab.Kleeblatt.desktop > "$daten/applications/bid.mordulab.Kleeblatt.desktop"
printf '#!/bin/sh\nPYTHONPATH="%s" exec python3 -m kleeblatt "$@"\n' "$daten/kleeblatt" > "$HOME/.local/bin/kleeblatt"
chmod 755 "$HOME/.local/bin/kleeblatt"
echo "Fertig. Kleeblatt steht jetzt in der App-Übersicht. Zum Ausprobieren ohne Server: kleeblatt --demo"
