"""Woher kommt ein Paket: vom System, selbst installiert oder als Abhängigkeit dazu?

apt merkt sich nur "manuell" und "automatisch", und in fertigen Images ist auch vieles vom System "manuell".
Darum zählen drei Hinweise zusammen: Priorität und Grundpakete samt allem, was sie brauchen, die Installationen vor
dem ersten Start (Image, Installer) und das, was laut apt-Protokoll danach ausdrücklich installiert wurde.
"""
import re

SELBST, DAZU, SYSTEM = "selbst", "dazu", "system"

GRUND = re.compile(r"ubuntu-(minimal|standard|server|desktop|cloud).*|task-.*|linux-.*|grub-.*|shim-signed|cloud-init|cloud-guest-utils"
                   r"|openssh-server|initramfs-tools|efibootmgr|eatmydata|ssh-import-id|debian-.*|raspberrypi-.*|oracle-cloud-agent")
WICHTIG = ("required", "important", "standard")


def _namen(feld):
    """'a (>= 1), b | c:any' -> a, b, c"""
    return [t.strip().split(" ")[0].split(":")[0] for t in re.split(r"[,|]", feld) if t.strip()]


def _installiert(verlauf):
    """(Startzeit, Name) aller ausdrücklich installierten Pakete aus /var/log/apt/history.log"""
    zeit = befehl = ""
    for z in verlauf:
        if z.startswith("Start-Date: "):
            zeit, befehl = " ".join(z.split()[1:]), ""
        elif z.startswith("Commandline: "):
            befehl = z
        elif z.startswith("Install: "):
            for name, klammer in re.findall(r"([^\s,()]+) \(([^)]*)\)", z):
                if "automatic" not in klammer:
                    yield zeit, name.split(":")[0], befehl


def bestimmen(pakete, manuell, verlauf, erststart):
    """pakete: {Name: (Priorität, notwendig, Abhängigkeiten, Provides)}, Ergebnis: {Name: SELBST | DAZU | SYSTEM}"""
    manuell = {m.split(":")[0] for m in manuell}
    bieter = {}
    for name, (_p, _e, _d, provides) in pakete.items():
        for p in _namen(provides):
            bieter.setdefault(p, []).append(name)

    fest = {n for n, (p, notwendig, _d, _v) in pakete.items() if p in WICHTIG or notwendig or n.startswith("linux-")}
    wurzeln = fest | {n for n in pakete if GRUND.fullmatch(n)}
    selbst = set()
    for zeit, name, befehl in _installiert(verlauf):
        if name not in pakete:
            continue
        # Der Agent des Cloud-Anbieters installiert von allein nach.
        if zeit <= erststart or "oracle-cloud-agent" in befehl:
            wurzeln.add(name)
            selbst.discard(name)
        elif name in manuell and name not in wurzeln:
            selbst.add(name)

    system, offen = set(), list(wurzeln)
    while offen:
        n = offen.pop()
        if n in system or n in selbst:
            continue
        system.add(n)
        for d in _namen(pakete[n][2]):
            offen += [x for x in ([d] if d in pakete else bieter.get(d, [])) if x not in system]
    return {n: SELBST if n in selbst or (n in manuell and n not in system) else SYSTEM if n in system else DAZU for n in pakete}
