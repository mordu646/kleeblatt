<p align="center"><img src="data/bid.mordulab.Kleeblatt.svg" alt="Kleeblatt logo" width="128"></p>

# Kleeblatt

**English** | [Deutsch](README.de.md)

Keep an eye on a handful of Debian and Ubuntu servers and keep them up to date. A small GTK4/Libadwaita app that works over plain SSH, without agents on the servers. *Kleeblatt* is German for cloverleaf: four servers, four leaves.

## Features

- **Overview**: CPU, RAM, storage, network traffic and response time of every server on one card
- **Reachability**: shows whether a server is reached via LAN, WAN or VPN, and whether it can reach the internet itself
- **Updates**: check, install, and if needed also those that remove packages. A preview shows what gets added or removed
- **Safe upgrades**: if the connection drops, `apt` keeps running on the server
- **Clean up**: removes packages that are no longer needed and old downloads (`apt-get autoremove` and `clean`), again with a preview
- **Restart**: with confirmation. Detects pending restarts and kernels that are installed but not active yet
- **New Ubuntu release**: shown as a hint, never installed
- **Software and services**: searchable lists of installed packages and systemd services. Packages are split into installed by you, dependencies and from the system
- **History**: charts for CPU, RAM, network and storage from 10 minutes to 30 days, recorded on your device while Kleeblatt is running
- **Certificates**: shows how long the servers' TLS certificates are still valid and warns three weeks before they expire
- **Notifications**: when a server disappears, a service fails, storage is almost full or a certificate is expiring (while Kleeblatt is running, can be turned off)
- **Backup**: packs selected folders, encrypts them with your password and uploads them to OneDrive, Google Drive or a folder on your device. Several destinations possible, selectable per server
- **Restore**: brings back individual folders, also to a freshly installed server
- **Several devices**: export and import the server list, without any keys
- Light and dark mode, German and English UI, built-in guide (F1)

Tested on Fedora 45 with servers running Ubuntu 24.04. Debian should work the same way but has not been tested yet.

## Screenshots

| Overview | Server |
|---|---|
| ![Overview](docs/screenshots/overview.png) | ![Server](docs/screenshots/server.png) |
| **Updates** | **Software** |
| ![Updates](docs/screenshots/updates.png) | ![Software](docs/screenshots/software.png) |
| **30-day history** | **Backup** |
| ![History](docs/screenshots/history.png) | ![Backup](docs/screenshots/backup.png) |
| ![Backup in the background](docs/screenshots/background.png) | |
| **Guide** | **About** |
| ![Guide](docs/screenshots/guide.png) | ![About](docs/screenshots/about.png) |

The screenshots show the demo with made-up servers.

## Requirements

- Linux with GTK 4 and Libadwaita 1.8 or newer
- `python3-gobject`, `python3-cairo` and the OpenSSH client
- `gnupg2` for backups, plus `rclone` for the cloud
- Servers with Debian or Ubuntu that you can reach with an SSH key

## Installation

```bash
git clone https://github.com/mordu646/kleeblatt.git
cd kleeblatt
./install.sh
```

The script puts the app into `~/.local`, no `sudo` needed. Start it from your application menu ("Kleeblatt").

Just looking, without installing and without servers: `python3 -m kleeblatt --demo`

Uninstall: `./uninstall.sh`

## Usage

1. Connect to a new server once in the terminal and confirm its fingerprint. Kleeblatt deliberately does not do that for you.
2. Click **+** and enter name, address and user. Hosts from `~/.ssh/config` are suggested.
3. Click a card for details, updates, software and services.

## Permissions on the servers

Viewing works with a normal user. Updates and restarts need `root` or `sudo` without a password. Run `sudo visudo -f /etc/sudoers.d/kleeblatt` on the server and add this line, replacing `USER`:

```
USER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot
```

To back up system folders, append `, /usr/bin/tar` to that line.

## Backup

- **Format:** `.tar.gz.gpg`, AES-256. Encryption happens on your device, the server never gets your cloud credentials. Every archive is read and verified in full before the upload.
- **Open without Kleeblatt:** `gpg -d FILE.tar.gz.gpg | tar -xz`
- **Password:** the archives are worthless without it. Keep it somewhere other than this device. An optional hint is stored unencrypted next to every archive.
- **Google Drive:** needs [your own client ID](https://rclone.org/drive/#making-your-own-client-id), because Google is ending rclone's shared access. OneDrive works directly.
- **In the background:** progress is shown at the bottom of the window, the other servers stay usable. Kleeblatt has to stay open.
- **Large folders:** your device temporarily needs as much free space as the archive takes. If space may run out here or at the destination, Kleeblatt asks first.
- **Scope:** only the selected folders, not a whole system. Backups run when you click the button, not on a schedule.
- **Game servers and databases:** best stopped first, otherwise a file may be saved in the middle of a change.

## Security

- Kleeblatt runs the normal `ssh` program. Keys, agent and `~/.ssh/config` work as in the terminal, the app never reads your keys.
- Cloud access is stored in `~/.config/kleeblatt/rclone.conf`, readable only by you. The archive password is kept in the GNOME keyring at most.
- Anyone who may run `apt-get` or `tar` as root can do practically anything on the server. With the line above, your SSH key is as valuable as root access.
- After a rejected key the app does not try again by itself, so `fail2ban` does not lock you out.
- Every command that runs on the servers is in [`kleeblatt/skripte.py`](kleeblatt/skripte.py).

## Troubleshooting

- **Key rejected:** check the user name. On Oracle Cloud it is often `ubuntu`.
- **Vulkan warnings in the terminal:** harmless.
- **Rendering glitches:** start with `GSK_RENDERER=cairo`.
- **Server list and settings are located in** `~/.config/kleeblatt`, the history in `~/.local/state/kleeblatt`.

## Development

| File | Purpose |
|---|---|
| `skripte.py` | commands for the servers |
| `verbindung.py` | SSH, server list, error messages |
| `auswertung.py` | turns output into numbers and lists |
| `waechter.py` | regular polling, one thread per server |
| `archiv.py` | history of readings (SQLite) |
| `melder.py` | when to send a notification |
| `herkunft.py` | packages from the system or installed by you |
| `app.py`, `ansichten.py`, `bausteine.py`, `dialoge.py`, `menue.py` | user interface |
| `i18n.py`, `hilfe.py` | translation and guide |
| `sicherung.py`, `ziele.py`, `sicherungsseite.py` | packing and restoring, destinations, their user interface |
| `demo.py` | made-up servers |

To add a new reading: print a section `@@name` in `skripte.py`, parse it in `auswertung.py`, show it in `ansichten.py`. Tests: `python3 -m unittest discover -s tests`

## Author

mordu – [wiki.mordulab.bid](https://wiki.mordulab.bid)

## License

MIT
