"""Fenster und Aktionen."""
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, __version__, auswertung, i18n, menue, sicherung, skripte, verbindung, ziele  # noqa: E402
from .ansichten import Karte, ServerSeite  # noqa: E402
from .bausteine import CSS, leeren  # noqa: E402
from .archiv import Archiv, DemoArchiv  # noqa: E402
from .demo import SERVER, Demo, DemoZiel, demo_sichern  # noqa: E402
from .dialoge import Protokoll, ServerDialog  # noqa: E402
from .i18n import tr  # noqa: E402
from .melder import Melder  # noqa: E402
from .sicherungsseite import einstellungen  # noqa: E402
from .waechter import Beobachter, im_hintergrund  # noqa: E402

FARBEN = {"auto": Adw.ColorScheme.DEFAULT, "hell": Adw.ColorScheme.FORCE_LIGHT, "dunkel": Adw.ColorScheme.FORCE_DARK}
TITEL = {"listen": "Nach Updates suchen", "upgrade": "Updates installieren", "voll": "Updates mit Paket-Entfernung",
         "aufraeumen": "Aufräumen"}


class Fenster(Adw.ApplicationWindow):
    def __init__(self, app, demo):
        super().__init__(application=app, title="Kleeblatt", default_width=1060, default_height=760)
        self.set_size_request(380, 420)
        self.ssh = Demo() if demo else verbindung.SSH()
        self.archiv = DemoArchiv() if demo else Archiv()
        self.melder = Melder(self._benachrichtigen, app.withdraw_notification, Gio.NetworkMonitor.get_default().get_network_available)
        self.connect("destroy", lambda _f: self.archiv.sichern())
        self.connect("close-request", self._schliessen)
        self.merkzettel = sicherung.Merkzettel(None) if demo else sicherung.Merkzettel()
        self.sicherer = demo_sichern if demo else sicherung.sichern
        self._wach, self._schluss = 0, False
        self.benutzt = set()        # Archive, aus denen gerade wiederhergestellt wird
        self.laeufe = set()         # laufende Sicherungen und Wiederherstellungen
        if demo:
            self.demoziele = {"onedrive": DemoZiel("OneDrive"), "ordner": DemoZiel("/run/media/backup", False)}
            self.merkzettel.ziel_dazu({"art": "onedrive"})
            self.merkzettel.ziel_dazu({"art": "ordner", "pfad": "/run/media/backup"})
            self.merkzettel.ordner_setzen(SERVER[0], ["/etc/nginx", "/var/www"])
            self.merkzettel.gesichert(SERVER[0], self.demoziele["onedrive"].liste()[0].zeit)
        else:
            im_hintergrund(sicherung.aufraeumen, lambda *_: None)
        self.nav = Adw.NavigationView()
        self.hinweise = Adw.ToastOverlay(child=self.nav)
        self.hinweise.set_vexpand(True)
        self.leisten = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        alles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        alles.append(self.hinweise)
        alles.append(self.leisten)
        self.set_content(alles)

        kopf = Adw.HeaderBar(title_widget=Adw.WindowTitle(title="Kleeblatt", subtitle=tr("Demo, keine echten Server") if demo else ""))
        neu = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=tr("Server hinzufügen"))
        neu.connect("clicked", lambda _b: self.bearbeiten(None))
        frisch = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=tr("Alle neu abfragen"))
        frisch.connect("clicked", lambda _b: [b.auffrischen() for b in self.beobachter])
        kopf.pack_start(neu)
        kopf.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menue.hauptmenue(), tooltip_text=tr("Menü"),
                                     primary=True))
        kopf.pack_end(Gtk.Button(icon_name="help-about-symbolic", tooltip_text=tr("Anleitung") + " (F1)", action_name="win.hilfe"))
        kopf.pack_end(frisch)

        self.karten = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=6, row_spacing=6,
                                  max_children_per_line=4, valign=Gtk.Align.START, margin_top=12, margin_bottom=18,
                                  margin_start=12, margin_end=12)
        leer = Adw.StatusPage(icon_name="network-server-symbolic", title=tr("Noch keine Server"),
                              description=tr("Trag deinen ersten Server ein. Kleeblatt meldet sich mit dem SSH-Schlüssel dieses Geräts an."))
        knopf = Gtk.Button(label=tr("Server hinzufügen"), css_classes=["pill", "suggested-action"], halign=Gtk.Align.CENTER)
        knopf.connect("clicked", lambda _b: self.bearbeiten(None))
        leer.set_child(knopf)
        self.stapel = Gtk.Stack()
        self.stapel.add_named(leer, "leer")
        self.stapel.add_named(Gtk.ScrolledWindow(child=self.karten, hscrollbar_policy=Gtk.PolicyType.NEVER), "karten")
        ansicht = Adw.ToolbarView(content=self.stapel)
        ansicht.add_top_bar(kopf)
        self.nav.add(Adw.NavigationPage(child=ansicht, title="Kleeblatt", tag="start"))

        self.beobachter = [self._beobachten(s) for s in (SERVER if demo else verbindung.laden())]
        self._karten_bauen()
        self._aktionen()

    def _beobachten(self, server):
        b = Beobachter(server, self.ssh, self.archiv)
        b.sicherung_alter = lambda: self.merkzettel.tage_her(server)
        # Erst melden, wenn das Fenster steht: beobachter wird im Aufbau noch gefüllt.
        b.connect("neu", lambda b: self.melder.pruefen(b, self.beobachter) if b in getattr(self, "beobachter", ()) else None)
        return b

    def ziel_oeffnen(self, z):
        return self.demoziele.get(z["art"]) if self.ssh.demo and z else ziele.oeffnen(z)

    def ziel(self, server):
        return self.ziel_oeffnen(self.merkzettel.ziel(server))

    def wach_halten(self, an):
        """Solange eine Sicherung läuft, geht das Gerät nicht von selbst in Bereitschaft, und GNOME fragt vor dem Abmelden nach."""
        app = self.get_application()
        if an and not self._wach:
            self._wach = app.inhibit(self, Gtk.ApplicationInhibitFlags.SUSPEND | Gtk.ApplicationInhibitFlags.LOGOUT,
                                     tr("Eine Sicherung läuft"))
        elif not an and self._wach:
            app.uninhibit(self._wach)
            self._wach = 0

    def sicherungen(self):
        def geaendert():
            seite = self.nav.get_visible_page()
            if isinstance(seite, ServerSeite):
                seite.sicherung.ziele_zeigen()
        einstellungen(self, geaendert)

    def _schliessen(self, _f):
        self.archiv.sichern()
        if any(b.schreibt for b in self.beobachter):
            self.melden(tr("Gerade wird auf einen Server geschrieben. Bitte warten, bis das fertig ist."))
            return True
        if not self.laeufe:
            return False
        titel = [k.titel for k in self._leisten() if k.offen]

        def ja():
            if any(b.schreibt for b in self.beobachter):
                self.melden(tr("Gerade wird auf einen Server geschrieben. Bitte warten, bis das fertig ist."))
                return
            # Erst schließen, wenn die Vorgänge ihre Zwischendateien aufgeräumt haben.
            self._schluss = True
            for k in self._leisten():
                if k.offen:
                    k.abbrechen()
            if not self.laeufe:
                self.destroy()
        self._fragen(tr("Trotzdem schließen?"), tr("Das läuft noch: {}. Beim Schließen wird es abgebrochen, und es bleibt keine Sicherung zurück.").format(
            ", ".join(titel)), tr("Abbrechen und schließen"), ja, True, tr("Weiterlaufen lassen"))
        return True

    # --- Laufende Vorgänge ---
    def _leisten(self):
        k = self.leisten.get_first_child()
        while k:
            danach = k.get_next_sibling()
            yield k
            k = danach

    def leiste_dazu(self, neu):
        for k in self._leisten():
            if not k.offen and k.server == neu.server:
                k.weg()
        self.leisten.append(neu)

    def lauf_zu_ende(self, b):
        if self._schluss:
            if not self.laeufe:
                self.destroy()
            return
        seite = self.nav.get_visible_page()
        if isinstance(seite, ServerSeite) and seite.b is b:
            seite.sicherung.archive_laden()

    def bescheid(self, server, titel, inhalt):
        """Meldung über GNOME, aber nur wenn das Fenster gerade nicht vorn ist."""
        if not self.is_active() and not self._schluss:
            self._benachrichtigen("sicherung-" + sicherung.schluessel(server), titel, inhalt)

    def _benachrichtigen(self, kennung, titel, inhalt):
        if self.ssh.demo or not i18n.melden():
            return
        n = Gio.Notification.new(titel)
        if inhalt:
            n.set_body(inhalt)
        n.set_default_action("app.zeigen")
        self.get_application().send_notification(kennung, n)

    # --- Menü ---
    def _aktionen(self):
        for name, tun in (
                ("neu", lambda: self.bearbeiten(None)), ("auffrischen", self.auffrischen), ("suchen", self.ueberall_suchen),
                ("exportieren", self.exportieren), ("importieren", self.importieren), ("zurueck", self.nav.pop),
                ("hilfe", lambda: menue.anleitung().present(self)), ("kuerzel", lambda: menue.kuerzel().present(self)),
                ("ueber", lambda: menue.ueber().present(self)), ("sicherungen", self.sicherungen)):
            a = Gio.SimpleAction(name=name)
            a.connect("activate", lambda _a, _p, tun=tun: tun())
            self.add_action(a)
        a = Gio.SimpleAction(name="melden", parameter_type=GLib.VariantType("s"))
        a.connect("activate", lambda _a, p: self.melden(p.get_string()))
        self.add_action(a)
        a = Gio.SimpleAction.new_stateful("benachrichtigen", None, GLib.Variant("b", i18n.melden()))
        a.connect("change-state", lambda a, w: (a.set_state(w), i18n.merken(melden=w.get_boolean())))
        self.add_action(a)
        for name, wert, tun in (("farbe", i18n.farbe(), self._farbe), ("sprache", i18n.sprache(), self._sprache)):
            a = Gio.SimpleAction.new_stateful(name, GLib.VariantType("s"), GLib.Variant("s", wert))
            a.connect("activate", tun)
            self.add_action(a)

    def _farbe(self, aktion, wert):
        aktion.set_state(wert)
        i18n.merken(farbe=wert.get_string())
        Adw.StyleManager.get_default().set_color_scheme(FARBEN[wert.get_string()])

    def _sprache(self, _aktion, wert):
        if wert.get_string() == i18n.sprache():
            return
        if any(b.vorgang for b in self.beobachter):
            self.melden(tr("Bitte warten, bis der laufende Vorgang fertig ist."))
            return
        i18n.merken(sprache=wert.get_string())
        for b in self.beobachter:
            b.beenden()
        Fenster(self.get_application(), self.ssh.demo).present()
        self.destroy()

    def auffrischen(self):
        seite = self.nav.get_visible_page()
        if isinstance(seite, ServerSeite):
            seite.auffrischen()
        else:
            for b in self.beobachter:
                b.auffrischen()

    def ueberall_suchen(self):
        """apt-get update auf allen erreichbaren Servern, ohne Protokollfenster."""
        offen = [b for b in self.beobachter if b.status == "online" and not b.vorgang]
        if not offen:
            self.melden(tr("Gerade ist kein Server bereit."))
            return
        rest, schlecht = len(offen), []

        def fertig(b, rc, fehler):
            nonlocal rest
            rest -= 1
            if fehler or rc:
                schlecht.append(b.server.name)
            self._vorgang(b, "")
            b.auffrischen()
            if not rest:
                self.melden(tr("Suche nach Updates fehlgeschlagen bei: {}").format(", ".join(schlecht)) if schlecht
                            else tr("Suche nach Updates abgeschlossen."))
        for b in offen:
            self._vorgang(b, tr("Sucht Updates …"))
            im_hintergrund(lambda b=b: self.ssh.verfolgen(b.server, skripte.aktion("listen"), lambda _z: None),
                           lambda rc, fehler, b=b: fertig(b, rc, fehler))

    def exportieren(self):
        def gewaehlt(dialog, ergebnis):
            try:
                ziel = dialog.save_finish(ergebnis)
            except GLib.Error:      # abgebrochen
                return
            try:
                Path(ziel.get_path()).write_text(verbindung.als_text([b.server for b in self.beobachter]))
                self.melden(tr("Serverliste exportiert. Sie enthält Adressen, aber keine Schlüssel."))
            except (OSError, TypeError) as e:
                self.melden(tr("Export fehlgeschlagen: {}").format(e))
        Gtk.FileDialog(initial_name="kleeblatt-server.json").save(self, None, gewaehlt)

    def importieren(self):
        if self.ssh.demo:
            self.melden(tr("In der Demo bleibt die Serverliste, wie sie ist."))
            return

        def gewaehlt(dialog, ergebnis):
            try:
                quelle = dialog.open_finish(ergebnis)
            except GLib.Error:
                return
            try:
                self.uebernehmen(verbindung.aus_text(Path(quelle.get_path()).read_text()))
            except (OSError, ValueError, TypeError) as e:
                self.melden(tr("Import fehlgeschlagen: {}").format(e))
        Gtk.FileDialog().open(self, None, gewaehlt)

    def uebernehmen(self, liste):
        da = {(b.server.adresse, b.server.port, b.server.benutzer) for b in self.beobachter}
        neu = [s for s in liste if (s.adresse, s.port, s.benutzer) not in da]
        self.beobachter += [self._beobachten(s) for s in neu]
        self._sichern()
        self.melden(tr("{} Server übernommen, {} schon vorhanden.").format(len(neu), len(liste) - len(neu)))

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
            neu = self._beobachten(s)
            if b:
                b.beenden()
                self.melder.vergessen(b)
                self.beobachter[self.beobachter.index(b)] = neu
                self.nav.pop_to_tag("start")
            else:
                self.beobachter.append(neu)
            self._sichern()
        if b and b.vorgang:
            self.melden(tr("Bitte warten, bis der laufende Vorgang fertig ist."))
            return
        ServerDialog(b.server if b else None, sichern).present(self)

    def entfernen(self, b):
        if b.vorgang:
            self.melden(tr("Bitte warten, bis der laufende Vorgang fertig ist."))
            return

        def ja():
            b.beenden()
            self.melder.vergessen(b)
            self.beobachter.remove(b)
            self.nav.pop_to_tag("start")
            self._sichern()
        self._fragen(tr("„{}“ entfernen?").format(b.server.name), tr("Der Eintrag verschwindet nur aus Kleeblatt. Am Server ändert sich nichts."),
                     tr("Entfernen"), ja, True)

    def terminal(self, b):
        try:
            self.ssh.terminal(b.server)
        except verbindung.Fehler as f:
            self.melden(str(f))

    # --- Aktionen auf dem Server ---
    def _fragen(self, titel, inhalt, ja_text, ja, gefahr=False, nein_text=""):
        d = Adw.AlertDialog(heading=titel, body=inhalt)
        d.add_response("nein", nein_text or tr("Abbrechen"))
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
        self._vorgang(b, tr("Prüfe …"))

        def fertig(text, fehler):
            self._vorgang(b, "")
            if fehler:
                self.melden(str(fehler))
                return
            alt, neu, weg = auswertung.vorschau(text)
            if name == "aufraeumen" and auswertung.laufender_kernel_faellt_weg(text):
                self.melden(tr("Der laufende Kernel würde entfernt. Bitte den Server zuerst neu starten."))
                return
            if name == "aufraeumen":
                self._aufraeumen_fragen(b, weg, auswertung.apt_cache(text))
                return
            if not (alt or neu or weg):
                self.melden(tr("Es gibt nichts zu installieren."))
                return
            teile = [tr("Aktualisiert: {}").format(len(alt))]
            if neu:
                teile.append(tr("Neu installiert: {}").format(", ".join(neu)))
            if weg:
                teile.append(tr("Entfernt: {}").format(", ".join(weg)))
            teile.append(tr("Dienste können dabei kurz neu starten."))
            self._fragen(tr("{} auf „{}“?").format(tr(TITEL[name]), b.server.name), "\n".join(teile), tr("Installieren"),
                         lambda: self._apt_start(b, name), bool(weg))
        im_hintergrund(lambda: self.ssh.ausfuehren(b.server, skripte.VORSCHAU[name], 90), fertig)

    def _aufraeumen_fragen(self, b, weg, cache):
        if not weg and not cache:
            self.melden(tr("Es gibt nichts aufzuräumen."))
            return
        teile = []
        if weg:
            teile.append(tr("Nicht mehr benötigte Pakete ({}): {}").format(len(weg), ", ".join(weg)))
        if cache:
            teile.append(tr("Heruntergeladene Paketdateien: {}").format(auswertung.groesse(cache)))
        self._fragen(tr("„{}“ aufräumen?").format(b.server.name), "\n\n".join(teile), tr("Aufräumen"),
                     lambda: self._apt_start(b, "aufraeumen"), bool(weg))

    def _apt_start(self, b, name):
        if b.vorgang:
            return
        self._vorgang(b, {"listen": tr("Sucht Updates …"), "aufraeumen": tr("Räumt auf …")}.get(name, tr("Installiert Updates …")))
        p = Protokoll(f"{tr(TITEL[name])}: {b.server.name}")
        p.present(self)

        def fertig(rc, fehler):
            self._vorgang(b, "")
            b.auffrischen()
            t = str(fehler) if fehler else tr("Fertig.") if rc == 0 else tr("apt meldet einen Fehler (Code {}). Details stehen im Protokoll.").format(rc)
            p.fertig(t)
            self.melden(f"{b.server.name}: {t}")
        im_hintergrund(lambda: self.ssh.verfolgen(b.server, skripte.aktion(name),
                                                  lambda z: GLib.idle_add(lambda: p.zeile(z) and False)), fertig)

    def neustart_fragen(self, b):
        def ja():
            if b.vorgang:
                return
            self._vorgang(b, tr("Startet neu …"))
            self.melder.neustart_erwartet(b)

            def fertig(_r, fehler):
                self._vorgang(b, "")
                self.melden(str(fehler) if fehler else tr("{} startet neu.").format(b.server.name))
                b.auffrischen()
            im_hintergrund(lambda: self.ssh.neustarten(b.server, skripte.NEUSTART), fertig)
        self._fragen(tr("„{}“ neu starten?").format(b.server.name), tr("Alle Dienste auf dem Server sind für kurze Zeit nicht erreichbar."),
                     tr("Neu starten"), ja, True)


class App(Adw.Application):
    def __init__(self, demo=False):
        super().__init__(application_id=APP_ID + (".Demo" if demo else ""), flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.demo = demo
        zeigen = Gio.SimpleAction(name="zeigen")
        zeigen.connect("activate", lambda *_: self.activate())
        self.add_action(zeigen)
        for aktion, (taste, _titel) in menue.KUERZEL.items():
            self.set_accels_for_action(aktion, [taste])

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        # Aus dem Quellordner gestartet ist das Symbol noch nicht im System.
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(Path(__file__).resolve().parent.parent / "data"))
        Gtk.Window.set_default_icon_name(APP_ID)
        Adw.StyleManager.get_default().set_color_scheme(FARBEN[i18n.farbe()])

    def do_activate(self):
        (self.get_active_window() or Fenster(self, self.demo)).present()


def main():
    demo = "--demo" in sys.argv
    if "--version" in sys.argv:
        print(__version__)
        return 0
    return App(demo).run([a for a in sys.argv if a != "--demo"])
