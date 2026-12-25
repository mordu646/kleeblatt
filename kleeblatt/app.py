"""Fenster und Aktionen."""
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, __version__, auswertung, skripte, verbindung  # noqa: E402
from .ansichten import Karte, ServerSeite  # noqa: E402
from .bausteine import CSS, leeren  # noqa: E402
from .demo import SERVER, Demo  # noqa: E402
from .dialoge import Protokoll, ServerDialog  # noqa: E402
from .waechter import Beobachter, im_hintergrund  # noqa: E402

TITEL = {"listen": "Nach Updates suchen", "upgrade": "Updates installieren", "voll": "Updates mit Paket-Entfernung"}


class Fenster(Adw.ApplicationWindow):
    def __init__(self, app, demo):
        super().__init__(application=app, title="Kleeblatt", default_width=1060, default_height=760)
        self.set_size_request(380, 420)
        self.ssh = Demo() if demo else verbindung.SSH()
        self.nav = Adw.NavigationView()
        self.hinweise = Adw.ToastOverlay(child=self.nav)
        self.set_content(self.hinweise)

        kopf = Adw.HeaderBar(title_widget=Adw.WindowTitle(title="Kleeblatt", subtitle="Demo, keine echten Server" if demo else ""))
        neu = Gtk.Button(icon_name="list-add-symbolic", tooltip_text="Server hinzufügen")
        neu.connect("clicked", lambda _b: self.bearbeiten(None))
        frisch = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Alle neu abfragen")
        frisch.connect("clicked", lambda _b: [b.auffrischen() for b in self.beobachter])
        kopf.pack_start(neu)
        ueber = Gio.Menu()
        ueber.append("Über Kleeblatt", "app.ueber")
        kopf.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=ueber, tooltip_text="Menü"))
        kopf.pack_end(frisch)

        self.karten = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=6, row_spacing=6,
                                  max_children_per_line=4, valign=Gtk.Align.START, margin_top=12, margin_bottom=18,
                                  margin_start=12, margin_end=12)
        leer = Adw.StatusPage(icon_name="network-server-symbolic", title="Noch keine Server",
                              description="Trag deinen ersten Server ein. Kleeblatt meldet sich mit dem SSH-Schlüssel dieses Geräts an.")
        knopf = Gtk.Button(label="Server hinzufügen", css_classes=["pill", "suggested-action"], halign=Gtk.Align.CENTER)
        knopf.connect("clicked", lambda _b: self.bearbeiten(None))
        leer.set_child(knopf)
        self.stapel = Gtk.Stack()
        self.stapel.add_named(leer, "leer")
        self.stapel.add_named(Gtk.ScrolledWindow(child=self.karten, hscrollbar_policy=Gtk.PolicyType.NEVER), "karten")
        ansicht = Adw.ToolbarView(content=self.stapel)
        ansicht.add_top_bar(kopf)
        self.nav.add(Adw.NavigationPage(child=ansicht, title="Kleeblatt", tag="start"))

        self.beobachter = [Beobachter(s, self.ssh) for s in (SERVER if demo else verbindung.laden())]
        self._karten_bauen()

    def _karten_bauen(self):
        k = self.karten.get_first_child()
        while k:
            k.get_child().loesen()
            k = k.get_next_sibling()
        leeren(self.karten)
        for b in self.beobachter:
            kind = Gtk.FlowBoxChild(child=Karte(b, self.oeffnen), focusable=False)
            self.karten.append(kind)
        self.stapel.set_visible_child_name("karten" if self.beobachter else "leer")

    def oeffnen(self, b):
        self.nav.push(ServerSeite(b, self))

    def melden(self, t):
        self.hinweise.add_toast(Adw.Toast(title=GLib.markup_escape_text(t), timeout=6))

    # --- Serverliste ---
    def _sichern(self):
        if not self.ssh.demo:
            verbindung.speichern([b.server for b in self.beobachter])
        self._karten_bauen()

    def bearbeiten(self, b):
        def sichern(s):
            neu = Beobachter(s, self.ssh)
            if b:
                b.beenden()
                self.beobachter[self.beobachter.index(b)] = neu
                self.nav.pop_to_tag("start")
            else:
                self.beobachter.append(neu)
            self._sichern()
        if b and b.vorgang:
            self.melden("Bitte warten, bis der laufende Vorgang fertig ist.")
            return
        ServerDialog(b.server if b else None, sichern).present(self)

    def entfernen(self, b):
        def ja():
            b.beenden()
            self.beobachter.remove(b)
            self.nav.pop_to_tag("start")
            self._sichern()
        self._fragen(f"„{b.server.name}“ entfernen?", "Der Eintrag verschwindet nur aus Kleeblatt. Am Server ändert sich nichts.",
                     "Entfernen", ja, True)

    def terminal(self, b):
        try:
            self.ssh.terminal(b.server)
        except verbindung.Fehler as f:
            self.melden(str(f))

    # --- Aktionen auf dem Server ---
    def _fragen(self, titel, inhalt, ja_text, ja, gefahr=False):
        d = Adw.AlertDialog(heading=titel, body=inhalt)
        d.add_response("nein", "Abbrechen")
        d.add_response("ja", ja_text)
        d.set_response_appearance("ja", Adw.ResponseAppearance.DESTRUCTIVE if gefahr else Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("nein")
        d.set_close_response("nein")
        d.connect("response", lambda _d, r: ja() if r == "ja" else None)
        d.present(self)

    def _vorgang(self, b, t):
        b.vorgang = t
        b.emit("neu")

    def apt(self, b, name):
        if b.vorgang:
            return
        if name == "listen":
            self._apt_start(b, name)
            return
        self._vorgang(b, "Prüfe …")

        def fertig(text, fehler):
            self._vorgang(b, "")
            if fehler:
                self.melden(str(fehler))
                return
            alt, neu, weg = auswertung.vorschau(text)
            if not (alt or neu or weg):
                self.melden("Es gibt nichts zu installieren.")
                return
            teile = [f"Aktualisiert: {len(alt)}"]
            if neu:
                teile.append(f"Neu installiert: {', '.join(neu)}")
            if weg:
                teile.append(f"Entfernt: {', '.join(weg)}")
            teile.append("Dienste können dabei kurz neu starten.")
            self._fragen(f"{TITEL[name]} auf „{b.server.name}“?", "\n".join(teile), "Installieren",
                         lambda: self._apt_start(b, name), bool(weg))
        im_hintergrund(lambda: self.ssh.ausfuehren(b.server, skripte.VORSCHAU[name], 90), fertig)

    def _apt_start(self, b, name):
        if b.vorgang:
            return
        self._vorgang(b, {"listen": "Sucht Updates …"}.get(name, "Installiert Updates …"))
        p = Protokoll(f"{TITEL[name]}: {b.server.name}")
        p.present(self)

        def fertig(rc, fehler):
            self._vorgang(b, "")
            b.auffrischen()
            t = str(fehler) if fehler else "Fertig." if rc == 0 else f"apt meldet einen Fehler (Code {rc}). Details stehen im Protokoll."
            p.fertig(t)
            self.melden(f"{b.server.name}: {t}")
        im_hintergrund(lambda: self.ssh.verfolgen(b.server, skripte.aktion(name),
                                                  lambda z: GLib.idle_add(lambda: p.zeile(z) and False)), fertig)

    def neustart_fragen(self, b):
        def ja():
            if b.vorgang:
                return
            self._vorgang(b, "Startet neu …")

            def fertig(_r, fehler):
                self._vorgang(b, "")
                self.melden(str(fehler) if fehler else f"{b.server.name} startet neu.")
                b.auffrischen()
            im_hintergrund(lambda: self.ssh.neustarten(b.server, skripte.NEUSTART), fertig)
        self._fragen(f"„{b.server.name}“ neu starten?", "Alle Dienste auf dem Server sind für kurze Zeit nicht erreichbar.",
                     "Neu starten", ja, True)


class App(Adw.Application):
    def __init__(self, demo=False):
        super().__init__(application_id=APP_ID + (".Demo" if demo else ""), flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.demo = demo
        ueber = Gio.SimpleAction(name="ueber")
        ueber.connect("activate", self._ueber)
        self.add_action(ueber)

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name(APP_ID)

    def do_activate(self):
        (self.get_active_window() or Fenster(self, self.demo)).present()

    def _ueber(self, *_):
        Adw.AboutDialog(application_name="Kleeblatt", application_icon=APP_ID, version=__version__, developer_name="mordu",
                        license_type=Gtk.License.MIT_X11,
                        comments="Kleiner Server-Manager für Debian-Systeme über SSH, ohne Agenten.").present(self.get_active_window())


def main():
    demo = "--demo" in sys.argv
    if "--version" in sys.argv:
        print(__version__)
        return 0
    return App(demo).run([a for a in sys.argv if a != "--demo"])
