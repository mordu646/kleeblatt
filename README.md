<p align="center">
  <img src="data/bid.mordulab.Kleeblatt.svg" width="96" alt="Kleeblatt icon">
</p>

# Kleeblatt

**Kleeblatt** keeps an eye on a handful of Debian and Ubuntu servers, keeps them up to date and backs up their folders. It is a small GTK4/Libadwaita app that works over plain SSH, without agents on the servers. The name is German for cloverleaf: four servers, four leaves.

🇩🇪 [Deutsche Version](README.de.md) · 📖 [Wiki](https://wiki.mordulab.bid)

[![Written in: Python](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/python-en.svg)](https://github.com/mordu646/kleeblatt)
[![License: MIT](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/mit-en.svg)](LICENSE)
[![Buy Me a Coffee: mordu](https://raw.githubusercontent.com/mordu646/mordu646/main/assets/badges/buy-me-a-coffee.svg)](https://buymeacoffee.com/mordu)

> **Prototype.** Tested on Fedora 45 with servers running Ubuntu 24.04. Debian should work the same way but has not been tested yet.
> For updates and restarts, your SSH key becomes as valuable as root access. Please read [Security](#security) first.

<p align="center">
  <img src="docs/screenshots/overview.png" width="640" alt="Kleeblatt showing four servers with CPU, RAM, storage and hints">
</p>

## Install

For Linux with GTK 4 and Libadwaita 1.8 or newer. On Fedora:

```bash
sudo dnf install git python3-gobject python3-cairo gtk4 libadwaita openssh-clients
git clone https://github.com/mordu646/kleeblatt.git
cd kleeblatt
./install.sh
```

The script puts the app into `~/.local`, no `sudo` needed. Then open **Kleeblatt** from your app menu.

- **For backups** you also need `gnupg2`, plus `rclone` for the cloud.
- **Just looking?** `python3 -m kleeblatt --demo` starts a demo in the cloned folder, without installing and without servers. The screenshots show it too.

## Usage

1. Connect to a new server once in the terminal and confirm its fingerprint. Kleeblatt deliberately does not do that for you. You need an SSH key for the server.
2. Click **+** and enter name, address and user. Hosts from `~/.ssh/config` are suggested.
3. Click a card for details, updates, software and services.

The interface is available in English and German, in light and dark mode. <kbd>F5</kbd> refreshes, <kbd>F1</kbd> opens the built-in guide.

| Feature | What it does |
|---|---|
| **Overview** | CPU, RAM, storage, network traffic and response time of every server on one card |
| **Reachability** | Shows whether a server is reached via LAN, WAN or VPN, and whether it can reach the internet itself |
| **Updates** | Check, install, and if needed also those that remove packages. A preview shows what gets added or removed |
| **Safe upgrades** | If the connection drops, `apt` keeps running on the server |
| **Clean up** | Removes packages that are no longer needed and old downloads (`apt-get autoremove` and `clean`), again with a preview |
| **Restart** | With confirmation. Detects pending restarts and kernels that are installed but not active yet |
| **New Ubuntu release** | Shown as a hint, never installed |
| **Software and services** | Searchable lists of installed packages and systemd services. Packages are split into installed by you, dependencies and from the system |
| **History** | Charts for CPU, RAM, network and storage from 10 minutes to 30 days, recorded on your device while Kleeblatt is running |
| **Certificates** | Shows how long the servers' TLS certificates are still valid and warns three weeks before they expire |
| **Notifications** | When a server disappears, a service fails, storage is almost full or a certificate is expiring (while Kleeblatt is running, can be turned off) |
| **Backup** | Packs selected folders, encrypts them with your password and uploads them to OneDrive, Google Drive or a folder on your device. Several destinations possible, selectable per server |
| **Restore** | Brings back individual folders, also to a freshly installed server |
| **Several devices** | Export and import the server list, without any keys |

<details>
<summary><b>More screenshots</b></summary>

| Server | Updates |
|---|---|
| ![Server](docs/screenshots/server.png) | ![Updates](docs/screenshots/updates.png) |
| **Software** | **30-day history** |
| ![Software](docs/screenshots/software.png) | ![30-day history](docs/screenshots/history.png) |
| **Backup** | **Backup in the background** |
| ![Backup](docs/screenshots/backup.png) | ![Backup in the background](docs/screenshots/background.png) |
| **Guide** | **About** |
| ![Guide](docs/screenshots/guide.png) | ![About](docs/screenshots/about.png) |

</details>

### Permissions on the servers

Viewing works with a normal user. Updates and restarts need `root` or `sudo` without a password. Run `sudo visudo -f /etc/sudoers.d/kleeblatt` on the server and add this line, replacing `USER`:

```
USER ALL=(root) NOPASSWD:SETENV: /usr/bin/apt-get, /usr/bin/systemctl reboot
```

To back up system folders, append `, /usr/bin/tar` to that line.

### Backup

- **Format:** `.tar.gz.gpg`, AES-256. Encryption happens on your device, the server never gets your cloud credentials. Every archive is read and verified in full before the upload.
- **Open without Kleeblatt:** `gpg -d FILE.tar.gz.gpg | tar -xz`
- **Password:** the archives are worthless without it. Keep it somewhere other than this device. An optional hint is stored unencrypted next to every archive.
- **Google Drive:** needs [your own client ID](https://rclone.org/drive/#making-your-own-client-id), because Google is ending rclone's shared access. OneDrive works directly.
- **In the background:** progress is shown at the bottom of the window, the other servers stay usable. Kleeblatt has to stay open.
- **Large folders:** your device temporarily needs as much free space as the archive takes. If space may run out here or at the destination, Kleeblatt asks first.
- **Scope:** only the selected folders, not a whole system. Backups run when you click the button, not on a schedule.
- **Game servers and databases:** best stopped first, otherwise a file may be saved in the middle of a change.

### Updates

Run `git pull` in the cloned folder, then `./install.sh` again.

## Security

- Kleeblatt runs the normal `ssh` program. Keys, agent and `~/.ssh/config` work as in the terminal, the app never reads your keys.
- Cloud access is stored in `~/.config/kleeblatt/rclone.conf`, readable only by you. The archive password is kept in the GNOME keyring at most.
- Anyone who may run `apt-get` or `tar` as root can do practically anything on the server. With the line above, your SSH key is as valuable as root access.
- After a rejected key the app does not try again by itself, so `fail2ban` does not lock you out.
- Every command that runs on the servers is in [`kleeblatt/skripte.py`](kleeblatt/skripte.py).

## Remove

Run this in the cloned folder:

```bash
./uninstall.sh
```

Your server list and settings in `~/.config/kleeblatt` and the history in `~/.local/state/kleeblatt` are kept. If you added the `sudo` line on a server, remove it there with `sudo rm /etc/sudoers.d/kleeblatt`.

## Troubleshooting

**The key is rejected.** Check the user name. On Oracle Cloud it is often `ubuntu`. Then refresh with <kbd>F5</kbd>.

**Vulkan warnings in the terminal.** They are harmless.

**Rendering glitches.** Start the app with `GSK_RENDERER=cairo ~/.local/bin/kleeblatt`.

**Something else?** Please open an [issue](https://github.com/mordu646/kleeblatt/issues), ideally with the terminal output. Remove server addresses and user names first.

<details>
<summary><b>For developers</b></summary>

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

</details>

## License

[MIT](LICENSE) © mordu

---
by **mordu** · [wiki.mordulab.bid](https://wiki.mordulab.bid)
