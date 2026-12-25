"""Server eintragen und Protokoll einer laufenden Aktion."""
from gi.repository import Adw, GLib, Gtk

from .bausteine import text
from .i18n import tr
from .verbindung import Server, config_hosts


class ServerDialog(Adw.Dialog):
    def __init__(self, server, sichern):
        super().__init__(title=tr("Server bearbeiten") if server else tr("Server hinzufügen"), content_width=460)
        self.sichern = sichern
        s = server or Server("", "")
        kopf = Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False)
        ab = Gtk.Button(label=tr("Abbrechen"))
        ab.connect("clicked", lambda _b: self.close())
        ok = Gtk.Button(label=tr("Speichern"), css_classes=["suggested-action"])
        ok.connect("clicked", self._speichern)
        kopf.pack_start(ab)
        kopf.pack_end(ok)

        seite = Adw.PreferencesPage()
        self.fehler = Adw.Banner()
        vorschlaege = config_hosts()
        if vorschlaege and not server:
            g = Adw.PreferencesGroup(title=tr("Aus ~/.ssh/config"))
            wahl = Adw.ComboRow(title=tr("Übernehmen"), model=Gtk.StringList.new([tr("Nichts"), *vorschlaege]))
            wahl.connect("notify::selected", lambda w, _p: self._uebernehmen(w.get_selected_item().get_string()
                                                                            if w.get_selected() else ""))
            g.add(wahl)
            seite.add(g)
        g = Adw.PreferencesGroup()
        self.name = Adw.EntryRow(title=tr("Name"), text=s.name)
        self.adresse = Adw.EntryRow(title=tr("Adresse (Hostname, IP oder Host aus ~/.ssh/config)"), text=s.adresse)
        for z in (self.name, self.adresse):
            g.add(z)
        seite.add(g)
        g = Adw.PreferencesGroup(description=tr("Leer lassen, dann gilt, was SSH auch im Terminal nimmt."))
        self.benutzer = Adw.EntryRow(title=tr("Benutzer"), text=s.benutzer)
        self.port = Adw.EntryRow(title=tr("Port"), text=str(s.port or ""), input_purpose=Gtk.InputPurpose.DIGITS)
        self.schluessel = Adw.EntryRow(title=tr("Pfad zum privaten Schlüssel"), text=s.schluessel)
        for z in (self.benutzer, self.port, self.schluessel):
            g.add(z)
        seite.add(g)
        ansicht = Adw.ToolbarView(content=seite)
        ansicht.add_top_bar(kopf)
        ansicht.add_top_bar(self.fehler)
        self.set_child(ansicht)
        self.set_default_widget(ok)

    def _uebernehmen(self, host):
        self.name.set_text(host)
        self.adresse.set_text(host)

    def _speichern(self, _b):
        try:
            port = self.port.get_text().strip()
            if port and not port.isdecimal():
                raise ValueError(tr("Der Port muss eine Zahl sein."))
            s = Server(self.name.get_text().strip(), self.adresse.get_text().strip(), self.benutzer.get_text().strip(),
                       int(port or 0), self.schluessel.get_text().strip())
            s.pruefen()
        except ValueError as e:
            self.fehler.set_title(str(e))
            self.fehler.set_revealed(True)
            return
        self.sichern(s)
        self.close()


class Protokoll(Adw.Dialog):
    """Zeigt die Ausgabe von apt. Schließen beendet den Vorgang nicht."""
    def __init__(self, titel):
        super().__init__(title=titel, content_width=760, content_height=480)
        self.puffer = Gtk.TextBuffer()
        self.feld = Gtk.TextView(buffer=self.puffer, editable=False, monospace=True, cursor_visible=False,
                                 wrap_mode=Gtk.WrapMode.WORD_CHAR, css_classes=["protokoll"])
        self.roll = Gtk.ScrolledWindow(child=self.feld, vexpand=True)
        self.kreisel = Adw.Spinner()
        self.status = text(tr("Läuft … Du kannst das Fenster schließen, der Vorgang geht weiter."), wrap=True, hexpand=True)
        fuss = Gtk.Box(spacing=10, margin_start=16, margin_end=16, margin_top=10, margin_bottom=10)
        fuss.append(self.kreisel)
        fuss.append(self.status)
        ansicht = Adw.ToolbarView(content=self.roll)
        ansicht.add_top_bar(Adw.HeaderBar())
        ansicht.add_bottom_bar(fuss)
        self.set_child(ansicht)

    def zeile(self, z):
        self.puffer.insert(self.puffer.get_end_iter(), z)
        rand = self.roll.get_vadjustment()
        GLib.idle_add(lambda: rand.set_value(rand.get_upper()) and False)

    def fertig(self, meldung):
        self.kreisel.set_visible(False)
        self.status.set_label(meldung)
