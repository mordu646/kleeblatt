"""Das Menü oben rechts und seine Dialoge: Anleitung, Tastenkürzel, Über."""
import platform

from gi.repository import Adw, Gio, GLib, Gtk

from . import APP_ID, __version__, hilfe
from .i18n import tr

WIKI = "https://wiki.mordulab.bid"
GITHUB = "https://github.com/mordu646/kleeblatt"

# Aktion: (Kürzel, Beschreibung)
KUERZEL = {
    "win.neu": ("<Control>n", "Server hinzufügen"),
    "win.auffrischen": ("F5", "Neu abfragen"),
    "win.suchen": ("<Control>u", "Überall nach Updates suchen"),
    "win.zurueck": ("<Alt>Left", "Zurück"),
    "win.hilfe": ("F1", "Anleitung"),
    "win.kuerzel": ("<Control>question", "Tastenkürzel"),
}


def _abschnitt(menue, *eintraege):
    a = Gio.Menu()
    for titel, ziel in eintraege:
        if isinstance(ziel, str):
            a.append(titel, ziel)
        else:
            a.append_submenu(titel, ziel)
    menue.append_section(None, a)


def _wahl(aktion, *paare):
    m = Gio.Menu()
    for titel, wert in paare:
        m.append(titel, f"{aktion}::{wert}")
    return m


def _hilfe_teil(m):
    _abschnitt(m, (tr("Tastenkürzel"), "win.kuerzel"), (tr("Anleitung"), "win.hilfe"), (tr("Über Kleeblatt"), "win.ueber"))
    return m


def hauptmenue():
    m = Gio.Menu()
    _abschnitt(m, (tr("Server hinzufügen …"), "win.neu"), (tr("Überall nach Updates suchen"), "win.suchen"),
               (tr("Alle neu abfragen"), "win.auffrischen"))
    _abschnitt(m, (tr("Sicherungen …"), "win.sicherungen"))
    _abschnitt(m, (tr("Serverliste exportieren …"), "win.exportieren"), (tr("Serverliste importieren …"), "win.importieren"))
    _abschnitt(m, (tr("Darstellung"), _wahl("win.farbe", (tr("Automatisch"), "auto"), (tr("Hell"), "hell"), (tr("Dunkel"), "dunkel"))),
               (tr("Sprache"), _wahl("win.sprache", ("Deutsch", "de"), ("English", "en"))), (tr("Benachrichtigungen"), "win.benachrichtigen"))
    return _hilfe_teil(m)


def servermenue():
    m = Gio.Menu()
    _abschnitt(m, (tr("Terminal öffnen"), "server.terminal"), (tr("Bearbeiten …"), "server.bearbeiten"),
               (tr("Entfernen …"), "server.entfernen"))
    _abschnitt(m, (tr("Sicherungen …"), "win.sicherungen"))
    return _hilfe_teil(m)


def _aufklappbar(titel, inhalt, offen=False):
    z = Adw.ExpanderRow(title=titel, use_markup=False, expanded=offen)
    r = Adw.ActionRow(activatable=False)
    r.set_child(Gtk.Label(label=inhalt, wrap=True, wrap_mode=2, xalign=0, selectable=True, margin_top=10, margin_bottom=10,
                          margin_start=12, margin_end=12))
    z.add_row(r)
    return z


def _dialog(titel, inhalt, breite, hoehe):
    d = Adw.Dialog(title=titel, content_width=breite, content_height=hoehe)
    a = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=inhalt, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
    a.add_top_bar(Adw.HeaderBar())
    d.set_child(a)
    return d


def anleitung():
    liste = Gtk.ListBox(css_classes=["boxed-list"], valign=Gtk.Align.START, selection_mode=Gtk.SelectionMode.NONE,
                        margin_top=12, margin_bottom=18, margin_start=12, margin_end=12)
    for i, (titel, inhalt) in enumerate(hilfe.kapitel()):
        liste.append(_aufklappbar(titel, inhalt, i == 0))
    return _dialog(tr("Anleitung"), liste, 540, 640)


def kuerzel():
    d = Adw.ShortcutsDialog()
    s = Adw.ShortcutsSection(title=tr("Allgemein"))
    for taste, titel in KUERZEL.values():
        s.add(Adw.ShortcutsItem.new(tr(titel), taste))
    d.add(s)
    return d


def ueber():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=6, margin_bottom=24, margin_start=18, margin_end=18)
    box.append(Gtk.Image(icon_name=APP_ID, pixel_size=112, margin_bottom=6))
    box.append(Gtk.Label(label="Kleeblatt", css_classes=["title-1"]))
    box.append(Gtk.Label(label=f"v{__version__}", css_classes=["dim-label"]))
    box.append(Gtk.Label(label=tr("von mordu")))
    links = Gtk.Box(halign=Gtk.Align.CENTER, margin_bottom=12)
    links.append(Gtk.LinkButton(uri=WIKI, label="wiki.mordulab.bid"))
    links.append(Gtk.LinkButton(uri=GITHUB, label="GitHub"))
    box.append(links)
    info = (f"Kleeblatt {__version__}\nPython {platform.python_version()}\n"
            f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}\n"
            f"Libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}.{Adw.get_micro_version()}\n"
            f"Kernel {platform.release()}")
    liste = Gtk.ListBox(css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE)
    for titel, inhalt in (
            (tr("Wofür ist das?"), tr("Vier Debianer, vier Blätter: Kleeblatt behält Server im Blick und hält sie aktuell. Ohne Agenten, "
                                      "ohne Webseite, nur mit SSH und den Schlüsseln dieses Geräts.")),
            (tr("Gebaut mit"), "Python 3\nGTK 4 / Libadwaita (PyGObject)\nOpenSSH"),
            (tr("Lizenz"), "MIT License\n(c) 2026 mordu"),
            (tr("Impressum"), f"mordu\n{WIKI}"),
            (tr("Systeminfo"), info)):
        z = _aufklappbar(titel, inhalt)
        if inhalt is info:
            k = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=tr("Kopieren"), valign=Gtk.Align.CENTER, css_classes=["flat"])
            k.connect("clicked", lambda b: (b.get_clipboard().set(info), b.activate_action("win.melden", GLib.Variant("s", tr("Kopiert.")))))
            z.add_suffix(k)
        liste.append(z)
    box.append(liste)
    return _dialog(tr("Über Kleeblatt"), box, 420, 600)
