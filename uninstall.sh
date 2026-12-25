#!/usr/bin/bash
# Entfernt Kleeblatt. Die Serverliste in ~/.config/kleeblatt bleibt liegen.
set -euo pipefail
daten="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -f -- "$daten"/kleeblatt/kleeblatt/*.py "$daten"/kleeblatt/kleeblatt/__pycache__/*.pyc
rmdir -- "$daten/kleeblatt/kleeblatt/__pycache__" "$daten/kleeblatt/kleeblatt" "$daten/kleeblatt" 2>/dev/null || true
rm -f -- "$daten/icons/hicolor/scalable/apps/bid.mordulab.Kleeblatt.svg" \
    "$daten/applications/bid.mordulab.Kleeblatt.desktop" "$HOME/.local/bin/kleeblatt"
[ ! -d "$daten/icons/hicolor" ] || touch "$daten/icons/hicolor"
echo "Entfernt."
