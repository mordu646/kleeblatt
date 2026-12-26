"""Der Reiter „Sicherung“ und seine Dialoge."""
import queue
import time

from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from . import APP_ID, sicherung, ziele
from .auswertung import groesse
from .bausteine import leeren, text
from .i18n import tr
from .sicherung import MINDESTLAENGE, Lauf
from .verbindung import Fehler
from .waechter import im_hintergrund

CLIENT_ID_ANLEITUNG = "https://rclone.org/drive/#making-your-own-client-id"
SPEICHERORT = "/root/kleeblatt-"
HINWEIS_ERKLAERUNG = ("Hilft dir später, dich zu erinnern. Er liegt unverschlüsselt bei den Sicherungen, "
                      "jeder mit Zugang zum Ziel kann ihn lesen.")


# --- Passwort im Schlüsselbund ---
def _schema():
    import gi
    gi.require_version("Secret", "1")
    from gi.repository import Secret
    return Secret, Secret.Schema.new(APP_ID, Secret.SchemaFlags.NONE, {"zweck": Secret.SchemaAttributeType.STRING})


def passwort_laden():
    try:
        secret, schema = _schema()
        return secret.password_lookup_sync(schema, {"zweck": "sicherung"}, None)
    except (GLib.Error, ValueError, ImportError):
        return None


def passwort_merken(wort):
    try:
        secret, schema = _schema()
        return secret.password_store_sync(schema, {"zweck": "sicherung"}, secret.COLLECTION_DEFAULT, tr("Kleeblatt: Passwort der Sicherungen"), wort, None)
    except (GLib.Error, ValueError, ImportError):
        return False


def _wann(zeit):
    return time.strftime("%d.%m.%Y %H:%M", time.localtime(zeit))


def _dialog(titel, inhalt, ok_text, fertig, breite=460):
    """Dialog mit Abbrechen und einem Hauptknopf. fertig() liefert True, wenn er zugehen darf."""
    d = Adw.Dialog(title=titel, content_width=breite)
    kopf = Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False)
    ab = Gtk.Button(label=tr("Abbrechen"))
    ab.connect("clicked", lambda _b: d.close())
    ok = Gtk.Button(label=ok_text, css_classes=["suggested-action"])
    ok.connect("clicked", lambda _b: d.close() if fertig() else None)
    kopf.pack_start(ab)
    kopf.pack_end(ok)
    d.meldung = Adw.Banner()
    ansicht = Adw.ToolbarView(content=inhalt)
    ansicht.add_top_bar(kopf)
    ansicht.add_top_bar(d.meldung)
    d.set_child(ansicht)
    d.set_default_widget(ok)
    d.ok = ok
    return d


def _warnen(d, t):
    d.meldung.set_title(t)
    d.meldung.set_revealed(bool(t))


def passwort_fragen(fenster, neu, antwort, hinweis=""):
    """antwort(passwort oder None). Bei neu wird es zweimal eingegeben und bekommt einen Hinweis, sonst wird hinweis angezeigt."""
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(description=(
        tr("Damit wird jede Sicherung verschlüsselt. Ohne dieses Passwort kommt niemand mehr an die Daten, auch du nicht. "
           "Bewahr es an einem Ort auf, den du auch ohne diesen Computer erreichst.") if neu
        else tr("Mit welchem Passwort wurde dieses Archiv verschlüsselt?")))
    eins, zwei = Adw.PasswordEntryRow(title=tr("Passwort")), Adw.PasswordEntryRow(title=tr("Passwort wiederholen"))
    merken = Adw.SwitchRow(title=tr("Im Schlüsselbund dieses Geräts merken"), active=neu)
    eins.set_activates_default(True)
    zwei.set_activates_default(True)
    tipp = Adw.EntryRow(title=tr("Hinweis (freiwillig)"), text=fenster.merkzettel.hinweis, max_length=200)
    if hinweis:
        g.add(Adw.ActionRow(title=tr("Dein Hinweis"), subtitle=hinweis, use_markup=False, css_classes=["property"]))
    g.add(eins)
    if neu:
        g.add(zwei)
    g.add(merken)
    seite.add(g)
    if neu:
        g = Adw.PreferencesGroup(description=tr(HINWEIS_ERKLAERUNG))
        g.add(tipp)
        seite.add(g)
    gegeben = []

    def fertig():
        w = eins.get_text()
        if neu and len(w) < MINDESTLAENGE:
            _warnen(d, tr("Bitte mindestens {} Zeichen verwenden.").format(MINDESTLAENGE))
            return False
        if neu and w != zwei.get_text():
            _warnen(d, tr("Die beiden Eingaben sind verschieden."))
            return False
        if not w:
            return False
        if neu:
            try:
                fenster.merkzettel.hinweis = sicherung.hinweis_pruefen(tipp.get_text(), w)
            except ValueError as e:
                _warnen(d, str(e))
                return False
        gegeben.append(w)
        if merken.get_active() and not passwort_merken(w):
            fenster.melden(tr("Das Passwort ließ sich nicht im Schlüsselbund speichern."))
        return True
    d = _dialog(tr("Passwort für Sicherungen"), seite, tr("Weiter"), fertig)
    d.connect("closed", lambda _d: antwort(gegeben[0] if gegeben else None))
    d.present(fenster)


# --- Einstellungen für alle Server ---
def einstellungen(fenster, geaendert):
    """Ziel, Passwort und Hinweis gelten für alle Server. geaendert() läuft nach jeder Änderung am Ziel."""
    merk = fenster.merkzettel
    seite = Adw.PreferencesPage()
    d = Adw.Dialog(title=tr("Sicherungen"), content_width=520)

    def zeile(gruppe, titel, tun):
        z = Adw.ActionRow(title=titel, use_markup=False)
        k = Gtk.Button(label=tr("Ändern …"), valign=Gtk.Align.CENTER)
        k.connect("clicked", lambda _k: tun())
        z.add_suffix(k)
        gruppe.add(z)
        return z

    def neu_zeigen():
        ziel = fenster.ziel()
        ziel_zeile.set_subtitle(tr("{}, Unterordner Kleeblatt").format(tr(ziel.titel)) if ziel else tr("Noch kein Ziel gewählt"))
        hinweis_zeile.set_subtitle(merk.hinweis or tr("Keiner"))

    def ziel_neu():
        neu_zeigen()
        geaendert()

    def passwort_neu():
        passwort_fragen(fenster, True, lambda p: (neu_zeigen(), passwort_stand()) if p else None)

    def passwort_stand():
        im_hintergrund(passwort_laden, lambda p, _f: passwort_zeile.set_subtitle(
            tr("Im Schlüsselbund dieses Geräts gespeichert") if p else tr("Nicht gespeichert, wird bei jeder Sicherung abgefragt")))

    g = Adw.PreferencesGroup(description=tr("Gilt für alle Server. Welche Ordner gesichert werden, wählst du beim jeweiligen Server."))
    ziel_zeile = zeile(g, tr("Ziel"), lambda: ziel_waehlen(fenster, ziel_neu))
    seite.add(g)
    g = Adw.PreferencesGroup(description=tr("Ein neues Passwort gilt nur für neue Sicherungen. Für ältere brauchst du weiter das alte."))
    passwort_zeile = zeile(g, tr("Passwort"), passwort_neu)
    hinweis_zeile = zeile(g, tr("Passwort-Hinweis"), lambda: hinweis_aendern(fenster, neu_zeigen))
    seite.add(g)
    neu_zeigen()
    passwort_stand()
    ansicht = Adw.ToolbarView(content=seite)
    ansicht.add_top_bar(Adw.HeaderBar())
    d.set_child(ansicht)
    d.present(fenster)


def hinweis_aendern(fenster, danach):
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(description=tr(HINWEIS_ERKLAERUNG))
    feld = Adw.EntryRow(title=tr("Hinweis"), text=fenster.merkzettel.hinweis, max_length=200, activates_default=True)
    nach = Adw.SwitchRow(title=tr("Auch zu vorhandenen Sicherungen legen"), active=bool(fenster.ziel()), sensitive=bool(fenster.ziel()),
                         subtitle=tr("Nur zu denen, die noch keinen Hinweis haben. Ausschalten, falls sie ein anderes Passwort haben."))
    g.add(feld)
    g.add(nach)
    seite.add(g)

    def fertig():
        # Ist kein Passwort gespeichert, lässt sich nicht prüfen, ob der Hinweis es verrät.
        try:
            h = sicherung.hinweis_pruefen(feld.get_text(), passwort_laden())
        except ValueError as e:
            _warnen(d, str(e))
            return False
        fenster.merkzettel.hinweis = h
        danach()
        ziel = fenster.ziel()
        if h and ziel and nach.get_active():
            def ablegen():
                offen = [a for a in ziel.liste() if not a.hinweis]
                for a in offen:
                    ziel.hinweis_schreiben(a.name, h)
                return len(offen)
            im_hintergrund(ablegen, lambda n, f: fenster.melden(tr("Der Hinweis liegt nicht bei allen vorhandenen Sicherungen: {}").format(f) if f else
                                                                tr("Hinweis gespeichert, zu {} vorhandenen Sicherungen gelegt.").format(n)))
        else:
            fenster.melden(tr("Hinweis gespeichert.") if h else tr("Hinweis entfernt. Bei vorhandenen Sicherungen bleibt er liegen."))
        return True
    d = _dialog(tr("Passwort-Hinweis"), seite, tr("Speichern"), fertig)
    d.present(fenster)


# --- Ziel wählen ---
def ziel_waehlen(fenster, danach):
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(description=tr("Hochgeladen werden nur verschlüsselte Archive, in einen Ordner namens Kleeblatt."))
    seite.add(g)
    da = ziele.rclone_da()

    def setzen(z):
        d.close()
        fenster.merkzettel.ziel = z
        danach()

    def verbinden(art, *zugang):
        d.close()
        lauf = Lauf()
        f = Fortschritt(tr("{} verbinden").format(ziele.NAMEN[art]), lauf)
        lauf.melden = f.melden
        f.present(fenster)

        def fertig(_r, fehler):
            f.schluss()
            if fehler:
                fenster.melden(str(fehler))
            else:
                fenster.merkzettel.ziel = {"art": art}
                fenster.melden(tr("{} ist verbunden.").format(ziele.NAMEN[art]))
                danach()
        im_hintergrund(lambda: ziele.verbinden(art, lauf, *zugang), fertig)

    def ordner():
        def gewaehlt(dialog, ergebnis):
            try:
                pfad = dialog.select_folder_finish(ergebnis).get_path()
            except GLib.Error:
                return
            if pfad:
                setzen({"art": "ordner", "pfad": pfad})
            else:
                fenster.melden(tr("Dieser Ort ist nicht als Ordner eingebunden."))
        Gtk.FileDialog().select_folder(fenster, None, gewaehlt)

    def cloud(art):
        if ziele.verbunden(art):
            setzen({"art": art})
        elif art == "google":
            d.close()
            google_zugang(fenster, lambda *z: verbinden(art, *z))
        else:
            verbinden(art)

    for art, symbol, unter in (
            ("ordner", "folder-symbolic", tr("Zum Beispiel eine externe Platte oder eine eingebundene Netzwerkfreigabe")),
            ("onedrive", "folder-remote-symbolic", tr("Anmeldung im Browser")),
            ("google", "folder-remote-symbolic", tr("Braucht einmalig einen eigenen, kostenlosen Zugang bei Google (etwa 10 Minuten)"))):
        z = Adw.ActionRow(title=tr(ziele.NAMEN[art]), subtitle=unter, activatable=True, sensitive=art == "ordner" or da)
        z.add_prefix(Gtk.Image(icon_name=symbol))
        if art != "ordner" and ziele.verbunden(art):
            neu = Gtk.Button(label=tr("Neu verbinden"), valign=Gtk.Align.CENTER, css_classes=["flat"])
            neu.connect("clicked", lambda _b, art=art: (d.close(), google_zugang(fenster, lambda *x: verbinden("google", *x)))
                        if art == "google" else verbinden(art))
            z.add_suffix(neu)
        z.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        z.connect("activated", lambda _z, art=art: ordner() if art == "ordner" else cloud(art))
        g.add(z)
    if not da:
        befehl = "sudo dnf install rclone"
        h = Adw.PreferencesGroup(title=tr("Für die Cloud fehlt rclone"),
                                 description=tr("Das Programm überträgt die Archive. Installiere es einmal im Terminal und öffne diesen Dialog danach neu:"))
        z = Adw.ActionRow(title=befehl, subtitle=tr("Unter Debian und Ubuntu: {}").format("sudo apt install rclone"), title_selectable=True)
        k = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=tr("Kopieren"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        k.connect("clicked", lambda _b: (Gdk.Display.get_default().get_clipboard().set(befehl), fenster.melden(tr("Kopiert."))))
        z.add_suffix(k)
        h.add(z)
        seite.add(h)
    d = Adw.Dialog(title=tr("Wohin sichern?"), content_width=500)
    ansicht = Adw.ToolbarView(content=seite)
    ansicht.add_top_bar(Adw.HeaderBar())
    d.set_child(ansicht)
    d.present(fenster)


def google_zugang(fenster, weiter):
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(title=tr("Eigener Zugang"), description=tr(
        "Google verlangt inzwischen, dass jeder einen eigenen Zugang anlegt. Die Anleitung von rclone führt Schritt für Schritt durch. "
        "Wichtig: die App dort am Ende veröffentlichen (Publish App), sonst läuft die Anmeldung nach 7 Tagen ab."))
    link = Adw.ActionRow(title=tr("Anleitung öffnen"), subtitle="rclone.org", activatable=True)
    link.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
    link.connect("activated", lambda _z: Gtk.UriLauncher(uri=CLIENT_ID_ANLEITUNG).launch(fenster, None, None))
    g.add(link)
    seite.add(g)
    g = Adw.PreferencesGroup(description=tr("Kleeblatt bekommt damit nur Zugriff auf Dateien, die es selbst hochgeladen hat."))
    kennung, geheim = Adw.EntryRow(title=tr("Client-ID")), Adw.PasswordEntryRow(title=tr("Client-Schlüssel (Client Secret)"))
    g.add(kennung)
    g.add(geheim)
    seite.add(g)

    def fertig():
        a, b = kennung.get_text().strip(), geheim.get_text().strip()
        if not a.endswith(".apps.googleusercontent.com") or not b:
            _warnen(d, tr("Bitte beide Werte eintragen. Die Client-ID endet auf .apps.googleusercontent.com."))
            return False
        GLib.idle_add(lambda: weiter(a, b) and False)
        return True
    d = _dialog(tr("Google Drive verbinden"), seite, tr("Verbinden"), fertig, 500)
    d.present(fenster)


# --- Fortschritt ---
class Fortschritt(Adw.Dialog):
    def __init__(self, titel, lauf):
        super().__init__(title=titel, content_width=440, can_close=False)
        self.lauf, self.offen = lauf, True
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_top=12, margin_bottom=24, margin_start=24, margin_end=24)
        self.zeile = text(tr("Beginne …"), wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        self.balken = Gtk.ProgressBar()
        self.knopf = Gtk.Button(label=tr("Abbrechen"), halign=Gtk.Align.CENTER, css_classes=["pill"])
        self.knopf.connect("clicked", self._abbrechen)
        for w in (self.zeile, self.balken, self.knopf):
            box.append(w)
        ansicht = Adw.ToolbarView(content=box)
        ansicht.add_top_bar(Adw.HeaderBar(show_end_title_buttons=False))
        self.set_child(ansicht)
        self.anteil = None
        self._takt = GLib.timeout_add(120, self._pulsieren)

    def _pulsieren(self):
        if self.offen and self.anteil is None:
            self.balken.pulse()
        return self.offen

    def _abbrechen(self, k):
        k.set_sensitive(False)
        self.lauf.abbrechen()

    def melden(self, t, anteil):
        """Darf aus jedem Thread kommen."""
        def setzen():
            if self.offen:
                self.anteil = anteil
                self.zeile.set_label(t)
                if anteil is not None:
                    self.balken.set_fraction(anteil)
            return False
        GLib.idle_add(setzen)

    def festhalten(self):
        """Ab hier wird auf dem Server geschrieben, ein Abbruch ließe halbe Ordner zurück."""
        GLib.idle_add(lambda: self.knopf.set_visible(False) and False)

    def schluss(self):
        self.offen = False
        self.force_close()


def _warten(frage):
    """Aus einem Hintergrund-Thread heraus im Fenster fragen: frage(antwort) läuft im Hauptthread."""
    q = queue.Queue()
    GLib.idle_add(lambda: frage(q.put) and False)
    return q.get()


# --- Der Reiter ---
class Sicherungsseite(Gtk.ScrolledWindow):
    def __init__(self, b, fenster):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.b, self.fenster, self.merk = b, fenster, fenster.merkzettel
        self.vorschlaege, self._lade = [], 0
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        self.set_child(Adw.Clamp(child=box, maximum_size=860))

        oben = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.knopf = Gtk.Button(label=tr("Jetzt sichern"), css_classes=["pill", "suggested-action"], halign=Gtk.Align.START)
        self.knopf.connect("clicked", lambda _k: self.sichern())
        self.stand = text("", "dim-label", wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        oben.append(self.knopf)
        oben.append(self.stand)
        box.append(oben)

        g = Adw.PreferencesGroup(title=tr("Ordner"), description=tr("Gesichert wird alles darin, mit Eigentümern und Rechten."))
        self.ordner_liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        g.add(self.ordner_liste)
        self.chips = Adw.WrapBox(child_spacing=6, line_spacing=6, margin_top=10)
        g.add(self.chips)
        box.append(g)

        self.archiv_gruppe = Adw.PreferencesGroup(title=tr("Vorhandene Sicherungen"))
        aus = Gtk.Button(label=tr("Aus Datei …"), css_classes=["flat"], valign=Gtk.Align.CENTER,
                         tooltip_text=tr("Ein heruntergeladenes Archiv auf diesem Server wiederherstellen"))
        aus.connect("clicked", lambda _k: self.aus_datei())
        self.aus_knopf = aus
        self.archiv_gruppe.set_header_suffix(aus)
        self.archive = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.archiv_gruppe.add(self.archive)
        box.append(self.archiv_gruppe)
        self._ordner_zeigen()
        self.zeigen()

    # --- Anzeige ---
    def zeigen(self):
        frei = self.b.status == "online" and not self.b.vorgang
        self.knopf.set_sensitive(frei and bool(self.merk.ordner(self.b.server)))
        self.aus_knopf.set_sensitive(frei)
        self.archive.set_sensitive(not self.b.vorgang)
        z, ziel = self.merk.zuletzt(self.b.server), self.fenster.ziel()
        self.stand.set_label((tr("Letzte Sicherung von diesem Gerät aus: {}.").format(_wann(z)) if z else tr("Von diesem Gerät aus noch nie gesichert."))
                             + " " + tr("Kleeblatt sichert nur, wenn du auf den Knopf klickst.") + "\n"
                             + (tr("Ziel: {}. Ändern kannst du es im Menü unter „Sicherungen“.").format(tr(ziel.titel)) if ziel else
                                tr("Noch kein Ziel gewählt. Das geht im Menü unter „Sicherungen“.")))

    def _ordner_zeigen(self):
        leeren(self.ordner_liste)
        gewaehlt = self.merk.ordner(self.b.server)
        for o in gewaehlt:
            z = Adw.ActionRow(title=o, use_markup=False)
            k = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=tr("Nicht mehr sichern"), valign=Gtk.Align.CENTER, css_classes=["flat"])
            k.connect("clicked", lambda _k, o=o: self._ordner_setzen([x for x in self.merk.ordner(self.b.server) if x != o]))
            z.add_suffix(k)
            self.ordner_liste.append(z)
        neu = Adw.EntryRow(title=tr("Ordner hinzufügen, zum Beispiel /etc/nginx"), show_apply_button=True)
        neu.connect("apply", lambda e: self._ordner_dazu(e.get_text()))
        self.ordner_liste.append(neu)
        leeren(self.chips)
        for v in self.vorschlaege:
            if not any(v == o or v.startswith(o + "/") for o in gewaehlt):
                k = Gtk.Button(child=Adw.ButtonContent(icon_name="list-add-symbolic", label=v), css_classes=["marke-knopf"])
                k.connect("clicked", lambda _k, v=v: self._ordner_dazu(v))
                self.chips.append(k)

    def _ordner_dazu(self, eingabe):
        da = self.merk.ordner(self.b.server)
        try:
            p = sicherung.pfad_pruefen(eingabe, da)
        except ValueError as e:
            self.fenster.melden(str(e))
            return
        # Ein übergeordneter Ordner ersetzt die, die schon darin liegen.
        self._ordner_setzen([o for o in da if not o.startswith(p + "/")] + [p])

    def _ordner_setzen(self, liste):
        self.merk.ordner_setzen(self.b.server, liste)
        self._ordner_zeigen()
        self.zeigen()

    def laden(self):
        ssh, server = self.b.ssh, self.b.server

        def fertig(t, fehler):
            if not fehler:
                self.vorschlaege = t.split()
                self._ordner_zeigen()
        im_hintergrund(lambda: ssh.ausfuehren(server, sicherung.skript_vorschlaege()), fertig)
        self.archive_laden()

    def _hinweis(self, t, unter=""):
        leeren(self.archive)
        self.archive.append(Adw.ActionRow(title=t, subtitle=unter, use_markup=False))

    def archive_laden(self):
        ziel = self.fenster.ziel()
        self._lade += 1
        nummer = self._lade
        if not ziel:
            self._hinweis(tr("Wähle zuerst ein Ziel."))
            return
        self._hinweis(tr("Lade …"))

        def fertig(liste, fehler):
            if nummer != self._lade:        # inzwischen wurde das Ziel gewechselt
                return
            if fehler:
                self._hinweis(tr("Nicht geladen"), str(fehler))
                return
            eigen = sicherung.archivname(self.b.server).split("/")[0]
            leeren(self.archive)
            for a in (a for a in liste if a.server == eigen):
                self.archive.append(self._archivzeile(a, _wann(a.zeit), groesse(a.groesse)))
            fremd = [a for a in liste if a.server != eigen]
            if len(fremd) == len(liste):
                self.archive.append(Adw.ActionRow(title=tr("Noch keine Sicherung von diesem Server"), use_markup=False))
            if fremd:
                e = Adw.ExpanderRow(title=tr("Von anderen Servern ({})").format(len(fremd)),
                                    subtitle=tr("Zum Umziehen oder nach einer Neuinstallation unter anderem Namen"))
                for a in fremd:
                    e.add_row(self._archivzeile(a, f"{a.server}, {_wann(a.zeit)}", groesse(a.groesse)))
                self.archive.append(e)
        im_hintergrund(ziel.liste, fertig)

    def _archivzeile(self, a, titel, unter):
        z = Adw.ActionRow(title=titel, subtitle=unter, use_markup=False)
        k = Gtk.Button(label=tr("Wiederherstellen …"), valign=Gtk.Align.CENTER)
        k.connect("clicked", lambda _k: self.wiederherstellen(a))
        w = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=tr("Sicherung löschen"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        w.connect("clicked", lambda _k: self.loeschen(a))
        z.add_suffix(k)
        z.add_suffix(w)
        return z

    # --- Aktionen ---
    def ziel_waehlen(self, danach=None):
        def fertig():
            self.zeigen()
            self.archive_laden()
            if danach:
                danach()
        if self.b.ssh.demo:
            self.fenster.melden(tr("In der Demo ist das Ziel fest eingestellt."))
        else:
            ziel_waehlen(self.fenster, fertig)

    def _lauf(self, titel, vorgang, tun, fertig):
        """tun(lauf, fortschritt) läuft im Hintergrund, der Server ist so lange für anderes gesperrt."""
        b, f = self.b, self.fenster
        lauf = Lauf()
        dialog = Fortschritt(titel, lauf)
        lauf.melden = dialog.melden
        f._vorgang(b, vorgang)
        f.laeufe.add(lauf)
        dialog.present(f)

        def ende(r, fehler):
            f.laeufe.discard(lauf)
            b.schreibt = False
            dialog.schluss()
            f._vorgang(b, "")
            if fehler and not isinstance(fehler, Fehler):
                fehler = tr("Unerwarteter Fehler: {}").format(fehler)
            if fehler:
                self._ergebnis(tr("Hat nicht geklappt"), str(fehler)) if getattr(fehler, "art", "") != "abbruch" else f.melden(str(fehler))
            else:
                fertig(r)
        im_hintergrund(lambda: tun(lauf, dialog), ende)

    def _ergebnis(self, titel, inhalt):
        d = Adw.AlertDialog(heading=titel, body=inhalt)
        d.add_response("ok", tr("OK"))
        d.present(self.fenster)

    def sichern(self):
        ziel = self.fenster.ziel()
        if not ziel:
            self.ziel_waehlen(self.sichern)
            return
        b, ordner = self.b, self.merk.ordner(self.b.server)
        if b.vorgang or not ordner:
            return

        def los(passwort):
            if not passwort or b.vorgang:
                return
            self._lauf(tr("„{}“ sichern").format(b.server.name), tr("Sichert …"),
                       lambda lauf, _d: self.fenster.sicherer(b.ssh, b.server, ordner, passwort, ziel, lauf, self.merk.hinweis), fertig)

        def fertig(e):
            self.merk.gesichert(b.server)
            b.emit("neu")
            self.zeigen()
            self.archive_laden()
            t = tr("{} Dateien ({}) sind als {} verschlüsselt gespeichert. Das Archiv wurde vorher vollständig geprüft.").format(
                e.inhalt.dateien, groesse(e.inhalt.bytes), groesse(e.groesse))
            if e.geaendert:
                t += "\n\n" + tr("Einige Dateien haben sich während der Sicherung geändert und können darin einen Zwischenstand haben. "
                                 "Für einen sauberen Stand die betroffenen Dienste oder Spielserver vorher anhalten.")
            if e.hinweis_fehlt:
                t += "\n\n" + tr("Der Passwort-Hinweis ließ sich nicht daneben ablegen.")
            self._ergebnis(tr("Sicherung fertig"), t)
        if b.ssh.demo:
            los("demo")
        else:
            im_hintergrund(passwort_laden, lambda p, _f: los(p) if p else passwort_fragen(self.fenster, True, los))

    def aus_datei(self):
        def gewaehlt(dialog, ergebnis):
            try:
                pfad = dialog.open_finish(ergebnis).get_path()
            except GLib.Error:
                return
            if pfad:
                self._wiederherstellen(pfad.rsplit("/", 1)[-1], lambda lauf, tun: tun(pfad), lambda: ziele.hinweis_datei(pfad))
        if self.b.ssh.demo:
            self.fenster.melden(tr("In der Demo gibt es nichts wiederherzustellen."))
        else:
            Gtk.FileDialog().open(self.fenster, None, gewaehlt)

    def wiederherstellen(self, a):
        if self.b.ssh.demo:
            self.fenster.melden(tr("In der Demo gibt es nichts wiederherzustellen."))
            return
        if self.b.status != "online":
            self.fenster.melden(tr("Der Server ist nicht erreichbar."))
            return
        ziel = self.fenster.ziel()
        self._wiederherstellen(f"{a.server}, {_wann(a.zeit)}", lambda lauf, tun: sicherung.holen(ziel, a.name, lauf, tun),
                               lambda: ziel.hinweis_lesen(a.name) if a.hinweis else "")

    def _wiederherstellen(self, titel, beschaffen, hinweis_holen):
        b, f = self.b, self.fenster
        if b.vorgang:
            return

        def tun(lauf, dialog):
            def mit_datei(datei):
                def fragen():
                    h = hinweis_holen()
                    return _warten(lambda antwort: passwort_fragen(f, False, antwort, h))
                passwort = passwort_laden() or fragen()
                while True:
                    if not passwort:
                        raise sicherung.Abbruch
                    try:
                        inhalt = sicherung.lesen(datei, passwort, lauf)
                        break
                    except Fehler as e:
                        if e.art != "passwort":
                            raise
                        f_text = str(e)
                        GLib.idle_add(lambda: f.melden(f_text) and False)
                        passwort = fragen()
                neben = SPEICHERORT + time.strftime("%Y-%m-%d_%H-%M-%S")
                wahl = _warten(lambda antwort: self._auswahl(titel, inhalt, neben, antwort))
                if not wahl:
                    raise sicherung.Abbruch
                ordner, daneben = wahl
                lauf.pruefen()
                b.schreibt = True
                dialog.festhalten()
                sicherung.wiederherstellen(b.ssh, b.server, datei, passwort, inhalt, ordner, neben if daneben else "", lauf)
                return ordner, neben if daneben else ""
            return beschaffen(lauf, mit_datei)

        def fertig(r):
            ordner, neben = r
            self._ergebnis(tr("Wiederhergestellt"), tr("Alles liegt auf „{}“ unter {}.").format(b.server.name, neben) if neben else
                           tr("Auf „{}“ zurückgespielt: {}. Starte die Dienste neu, die diese Ordner benutzen.").format(
                               b.server.name, ", ".join("/" + o for o in ordner)))
        self._lauf(tr("Wiederherstellen"), tr("Stellt wieder her …"), tun, fertig)

    def _auswahl(self, titel, inhalt, neben, antwort):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        schalter = {}
        for o in inhalt.ordner:
            schalter[o] = Adw.SwitchRow(title="/" + o, active=True, use_markup=False)
            liste.append(schalter[o])
        box.append(liste)
        wohin = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        daneben = Gtk.CheckButton(valign=Gtk.Align.CENTER, active=True)
        original = Gtk.CheckButton(valign=Gtk.Align.CENTER, group=daneben)
        for k, t, u in ((daneben, tr("In einen neuen Ordner"), neben),
                        (original, tr("An den ursprünglichen Ort"), tr("Überschreibt gleichnamige Dateien. Dateien, die nur auf dem Server liegen, bleiben. "
                                                                     "Dienste, die diese Ordner benutzen, vorher stoppen."))):
            z = Adw.ActionRow(title=t, subtitle=u, use_markup=False, activatable_widget=k)
            z.add_prefix(k)
            wohin.append(z)
        box.append(wohin)
        d = Adw.AlertDialog(heading=tr("Auf „{}“ wiederherstellen?").format(self.b.server.name), extra_child=box, prefer_wide_layout=True,
                            body=tr("Sicherung: {}\n{} Dateien, entpackt {}. Das Archiv ist vollständig und unbeschädigt.").format(
                                titel, inhalt.dateien, groesse(inhalt.bytes)))
        d.add_response("nein", tr("Abbrechen"))
        d.add_response("ja", tr("Wiederherstellen"))
        d.set_default_response("nein")
        d.set_close_response("nein")

        def faerben(*_):
            d.set_response_appearance("ja", Adw.ResponseAppearance.DESTRUCTIVE if original.get_active() else Adw.ResponseAppearance.SUGGESTED)
            d.set_response_enabled("ja", any(s.get_active() for s in schalter.values()))
        original.connect("toggled", faerben)
        for s in schalter.values():
            s.connect("notify::active", faerben)
        faerben()
        d.connect("response", lambda _d, r: antwort(([o for o, s in schalter.items() if s.get_active()], daneben.get_active()) if r == "ja" else None))
        d.present(self.fenster)

    def loeschen(self, a):
        ziel = self.fenster.ziel()

        def ja():
            im_hintergrund(lambda: ziel.loeschen(a.name),
                           lambda _r, fehler: (self.fenster.melden(str(fehler) if fehler else tr("Sicherung gelöscht.")), self.archive_laden()))
        self.fenster._fragen(tr("Sicherung löschen?"), tr("{}, {}. Sie landet im Papierkorb des Ziels und belegt dort Platz, bis er geleert wird.").format(
            f"{a.server}, {_wann(a.zeit)}", groesse(a.groesse)), tr("Löschen"), ja, True)
