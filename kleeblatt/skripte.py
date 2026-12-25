"""Alles, was auf den Servern ausgeführt wird, steht in dieser Datei.

Die Skripte laufen über die Standardeingabe von `ssh ... sh -s`. Auf dem Server wird nichts installiert.
Jeder Abschnitt der Ausgabe beginnt mit @@name, ausgewertet wird er in auswertung.py.
"""

# Alle paar Sekunden: nur /proc und df, ohne sudo.
METRIKEN = r"""
LC_ALL=C; export LC_ALL
echo @@cpu; head -n 1 /proc/stat
echo @@kerne; grep -c ^processor /proc/cpuinfo
echo @@speicher; grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
echo @@last; cat /proc/loadavg
echo @@laufzeit; cat /proc/uptime
echo @@route; awk '$2 == "00000000" { print $1; exit }' /proc/net/route
echo @@netz; cat /proc/net/dev
echo @@platten; df -PkTl -x tmpfs -x devtmpfs -x overlay -x squashfs -x efivarfs 2>/dev/null | tail -n +2
echo @@fertig
"""

# Beim Verbinden, nach Aktionen und alle 15 Minuten: Systemzustand und offene Updates, ohne sudo.
SYSTEM = r"""
LC_ALL=C; export LC_ALL
echo @@os; cat /etc/os-release
echo @@kernel; uname -r; uname -m
echo @@kernel_neu; ls -v /boot/vmlinuz-* 2>/dev/null | sed 's|.*/vmlinuz-||'
echo @@neustart; [ -e /run/reboot-required ] && echo ja
echo @@release; cat /var/lib/ubuntu-release-upgrader/release-upgrade-available 2>/dev/null
echo @@fehler; systemctl --failed --no-legend --plain 2>/dev/null | awk '{ print $1 }'
echo @@updates; apt list --upgradable 2>/dev/null
echo @@gehalten; apt-mark showhold 2>/dev/null
echo @@listenalter
neu=$(ls -td /var/lib/apt/periodic/update-success-stamp /var/lib/apt/lists/partial /var/lib/apt/lists 2>/dev/null | head -n 1)
[ -n "$neu" ] && echo $(( $(date +%s) - $(stat -c %Y "$neu") ))
echo @@internet
if command -v ping >/dev/null; then
    ping -n -c 1 -W 2 deb.debian.org 2>/dev/null | sed -n 's/.*time=\([0-9.]*\).*/\1/p' | grep . || echo nein
fi
echo @@fertig
"""

SOFTWARE = r"""
LC_ALL=C dpkg-query -W -f='${db:Status-Abbrev}\t${binary:Package}\t${Version}\t${Installed-Size}\t${binary:Summary}\n'
"""

DIENSTE = r"""
LC_ALL=C systemctl list-units --type=service --all --no-legend --plain --no-pager
"""

# sudo nur, wenn der Benutzer nicht ohnehin root ist. -n: niemals nach einem Passwort fragen.
_ROOT = r"""
LC_ALL=C; export LC_ALL
als_root() {
    if [ "$(id -u)" = 0 ]; then env DEBIAN_FRONTEND=noninteractive "$@"
    else sudo -n DEBIAN_FRONTEND=noninteractive "$@"; fi
}
"""

# Bestehende Konfigurationsdateien bleiben erhalten; auf eine fremde apt-Sperre wird bis zu 60 s gewartet.
_APT = ("apt-get -y -o DPkg::Lock::Timeout=60 "
        "-o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold ")

APT_BEFEHLE = {
    "listen": "apt-get -o DPkg::Lock::Timeout=60 update",
    "upgrade": _APT + "upgrade --with-new-pkgs",
    "voll": _APT + "full-upgrade",
    "aufraeumen": _APT + "autoremove && als_root apt-get clean",
}

VORSCHAU = {
    "upgrade": "LC_ALL=C apt-get -s upgrade --with-new-pkgs\n",
    "voll": "LC_ALL=C apt-get -s full-upgrade\n",
    # du darf den Unterordner partial nicht lesen und endet dann mit einem Fehler, das ist hier egal.
    "aufraeumen": "LC_ALL=C apt-get -s autoremove || exit\n"
                  "echo \"@@cache $(du -sk /var/cache/apt/archives 2>/dev/null | cut -f1)\"\n"
                  "echo \"@@laeuft $(uname -r)\"\n",
}


def aktion(name):
    """Der Vorgang läuft abgekoppelt: Reißt die Verbindung ab, bricht dpkg nicht mittendrin ab."""
    return _ROOT + r"""
echo @@start
log=$(mktemp) || exit 1
( trap '' HUP PIPE; als_root """ + APT_BEFEHLE[name] + r"""; echo "@@ende $?" ) >"$log" 2>&1 </dev/null &
tail -n +1 -f --pid=$! "$log"
rm -f "$log"
"""


NEUSTART = _ROOT + "als_root systemctl reboot\n"
