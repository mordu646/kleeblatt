import os
from pathlib import Path

ORDNER = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kleeblatt"
SERVERLISTE = ORDNER / "server.json"
EINSTELLUNGEN = ORDNER / "einstellungen.json"
ARCHIV = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "kleeblatt" / "verlauf.db"
