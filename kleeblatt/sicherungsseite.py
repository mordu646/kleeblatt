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
    """Ziele, Passwort und Hinweis gelten für alle Server. geaendert() läuft nach jeder Änderung an den Zielen."""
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
        hinweis_zeile.set_subtitle(merk.hinweis or tr("Keiner"))

    def ziele_zeigen():
        leeren(liste)
        for z in merk.ziele:
            ziel = fenster.ziel_oeffnen(z)
            reihe = Adw.ActionRow(title=tr(ziel.titel), subtitle=tr("Frage den freien Platz ab …"), use_markup=False)
            reihe.add_prefix(Gtk.Image(icon_name="folder-symbolic" if z["art"] == "ordner" else "folder-remote-symbolic"))
            k = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=tr("Ziel entfernen"), valign=Gtk.Align.CENTER, css_classes=["flat"])
            k.connect("clicked", lambda _k, z=z, ziel=ziel: ziel_weg(z, ziel))
            reihe.add_suffix(k)
            liste.append(reihe)
            im_hintergrund(ziel.frei, lambda n, f, reihe=reihe: reihe.set_subtitle(
                str(f) if f else tr("{} frei").format(groesse(n)) if n is not None else tr("Freier Platz unbekannt")))
        dazu = Adw.ButtonRow(title=tr("Ziel hinzufügen …"), start_icon_name="list-add-symbolic")
        dazu.connect("activated", lambda _z: fenster.melden(tr("In der Demo sind die Ziele fest eingestellt.")) if fenster.ssh.demo else
                     ziel_waehlen(fenster, lambda _z: ziel_neu()))
        liste.append(dazu)

    def ziel_neu():
        ziele_zeigen()
        geaendert()

    def ziel_weg(z, ziel):
        def ja():
            merk.ziel_weg(z, [b.server for b in fenster.beobachter])
            if z["art"] != "ordner":
                ziele.trennen(z["art"])
            ziel_neu()
        if fenster.ssh.demo:
            fenster.melden(tr("In der Demo sind die Ziele fest eingestellt."))
        elif fenster.laeufe:
            fenster.melden(tr("Bitte warten, bis der laufende Vorgang fertig ist."))
        else:
            fenster._fragen(tr("„{}“ entfernen?").format(tr(ziel.titel)), tr(
                "Die Sicherungen dort bleiben liegen. Server, die hierhin gesichert haben, brauchen danach ein neues Ziel."), tr("Entfernen"), ja, True)

    def passwort_neu():
        passwort_fragen(fenster, True, lambda p: (neu_zeigen(), passwort_stand()) if p else None)

    def passwort_stand():
        im_hintergrund(passwort_laden, lambda p, _f: passwort_zeile.set_subtitle(
            tr("Im Schlüsselbund dieses Geräts gespeichert") if p else tr("Nicht gespeichert, wird bei jeder Sicherung abgefragt")))

    g = Adw.PreferencesGroup(description=tr("Welches Ziel und welche Ordner ein Server benutzt, wählst du bei ihm unter „Sicherung“."),
                             title=tr("Ziele"))
    liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
    g.add(liste)
    seite.add(g)
    g = Adw.PreferencesGroup(title=tr("Passwort"), description=tr("Gilt für alle Server. Ein neues Passwort gilt nur für neue Sicherungen. Für ältere brauchst du weiter das alte."))
    passwort_zeile = zeile(g, tr("Passwort"), passwort_neu)
    hinweis_zeile = zeile(g, tr("Passwort-Hinweis"), lambda: hinweis_aendern(fenster, neu_zeigen))
    seite.add(g)
    neu_zeigen()
    ziele_zeigen()
    passwort_stand()
    ansicht = Adw.ToolbarView(content=seite)
    ansicht.add_top_bar(Adw.HeaderBar())
    d.set_child(ansicht)
    d.present(fenster)


def hinweis_aendern(fenster, danach):
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(description=tr(HINWEIS_ERKLAERUNG))
    feld = Adw.EntryRow(title=tr("Hinweis"), text=fenster.merkzettel.hinweis, max_length=200, activates_default=True)
    nach = Adw.SwitchRow(title=tr("Auch zu vorhandenen Sicherungen legen"), active=bool(fenster.merkzettel.ziele), sensitive=bool(fenster.merkzettel.ziele),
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
        alle = [] if fenster.ssh.demo else [fenster.ziel_oeffnen(z) for z in fenster.merkzettel.ziele]
        if h and alle and nach.get_active():
            def ablegen():
                n, fehler = 0, None
                for ziel in alle:       # ein abgestecktes Laufwerk soll die anderen Ziele nicht aufhalten
                    try:
                        for a in ziel.liste():
                            if not a.hinweis:
                                ziel.hinweis_schreiben(a.name, h)
                                n += 1
                    except Fehler as e:
                        fehler = e
                if fehler:
                    raise fehler
                return n
            im_hintergrund(ablegen, lambda n, f: fenster.melden(tr("Der Hinweis liegt nicht bei allen vorhandenen Sicherungen: {}").format(f) if f else
                                                                tr("Hinweis gespeichert, zu {} vorhandenen Sicherungen gelegt.").format(n)))
        else:
            fenster.melden(tr("Hinweis gespeichert.") if h else tr("Hinweis entfernt. Bei vorhandenen Sicherungen bleibt er liegen."))
        return True
    d = _dialog(tr("Passwort-Hinweis"), seite, tr("Speichern"), fertig)
    d.present(fenster)


# --- Ziel wählen ---
def ziel_waehlen(fenster, danach):
    """Neues Ziel anlegen, danach(ziel)"""
    seite = Adw.PreferencesPage()
    g = Adw.PreferencesGroup(description=tr("Hochgeladen werden nur verschlüsselte Archive, in einen Ordner namens Kleeblatt."))
    seite.add(g)
    da = ziele.rclone_da()

    def setzen(z):
        d.close()
        fenster.merkzettel.ziel_dazu(z)
        danach(z)

    def verbinden(art, *zugang):
        d.close()
        if fenster.laeufe:      # die Zugangsdaten könnten gerade für eine Übertragung benutzt und erneuert werden
            fenster.melden(tr("Bitte warten, bis der laufende Vorgang fertig ist."))
            return
        lauf = Lauf()
        f = Fortschritt(tr("{} verbinden").format(ziele.NAMEN[art]), lauf)
        lauf.melden = f.melden
        f.present(fenster)

        def fertig(_r, fehler):
            f.schluss()
            if fehler:
                fenster.melden(str(fehler))
            else:
                fenster.merkzettel.ziel_dazu({"art": art})
                fenster.melden(tr("{} ist verbunden.").format(ziele.NAMEN[art]))
                danach({"art": art})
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

    def schluss(self):
        self.offen = False
        self.force_close()


class Leiste(Gtk.Box):
    """Ein laufender Vorgang unten im Fenster. Bleibt nach dem Ende mit dem Ergebnis stehen, bis man sie schließt."""
    def __init__(self, fenster, server, titel, lauf):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6, css_classes=["leiste"])
        self.fenster, self.server, self.titel, self.lauf = fenster, server, titel, lauf
        self.offen, self.anteil, self._frage, self._stellen, self._beruehrt = True, None, None, None, time.monotonic()
        oben = Gtk.Box(spacing=12)
        texte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True, valign=Gtk.Align.CENTER)
        self.zeile, self.prozent = text(tr("Beginne …"), "caption", "dim-label"), text("", "numeric")
        texte.append(text(titel, "heading"))
        texte.append(self.zeile)
        self.antworten = Gtk.Button(label=tr("Antworten …"), valign=Gtk.Align.CENTER, visible=False, css_classes=["suggested-action"])
        self.antworten.connect("clicked", lambda _k: self._stellen_jetzt())
        self.knopf = Gtk.Button(label=tr("Abbrechen"), valign=Gtk.Align.CENTER)
        self.knopf.connect("clicked", lambda _k: self.abbrechen())
        for w in (texte, self.prozent, self.antworten, self.knopf):
            oben.append(w)
        self.oben, self.balken = oben, Gtk.ProgressBar()
        self.balken.update_property([Gtk.AccessibleProperty.LABEL], [titel])
        self.append(oben)
        self.append(self.balken)
        lauf.melden = self.melden
        GLib.timeout_add(120, self._pulsieren)

    def _pulsieren(self):
        if self.offen and self.anteil is None and not self._stellen:
            self.balken.pulse()
        return self.offen

    def abbrechen(self):
        self.knopf.set_sensitive(False)
        self.lauf.abbrechen()
        self._stellen = None
        self.antworten.set_visible(False)
        if self._frage:
            self._frage.put(None)

    def melden(self, t, anteil):
        """Darf aus jedem Thread kommen."""
        t = f"{self.lauf.schritt}: {t}" if self.lauf.schritt else t

        def setzen():
            if self.offen:
                self.anteil = anteil
                self.zeile.set_label(t)
                self.zeile.set_tooltip_text(t)
                self.prozent.set_label("" if anteil is None else f"{int(anteil * 100)} %")
                if anteil is not None:
                    self.balken.set_fraction(anteil)
            return False
        GLib.idle_add(setzen)

    def festhalten(self):
        """Ab hier wird auf dem Server geschrieben, ein Abbruch ließe halbe Ordner zurück."""
        GLib.idle_add(lambda: self.knopf.set_visible(False) and False)

    def fragen(self, stellen):
        """Aus dem Hintergrund-Thread: stellen(antwort) läuft im Hauptthread. None, wenn abgebrochen wurde.

        Kommt die Frage erst nach einer Weile, macht der Benutzer längst etwas anderes. Dann wartet sie in der Leiste.
        """
        q = self._frage = queue.Queue()

        def zeigen():
            if self.lauf.stopp.is_set():
                q.put(None)
                return
            self._stellen = lambda: stellen(q.put)
            if time.monotonic() - self._beruehrt < 20 and not self.fenster.get_visible_dialog():
                self._stellen_jetzt()
                return
            self.zeile.set_label(tr("Wartet auf deine Antwort"))
            self.prozent.set_label("")
            self.antworten.set_visible(True)
            self.fenster.bescheid(self.server, self.titel, tr("Wartet auf deine Antwort"))
        GLib.idle_add(lambda: zeigen() and False)
        antwort = q.get()
        self._beruehrt = time.monotonic()
        return antwort

    def _stellen_jetzt(self):
        self.antworten.set_visible(False)
        stellen, self._stellen = self._stellen, None
        if stellen:
            stellen()

    def ergebnis(self, titel, inhalt):
        self.offen = False
        self.zeile.set_label(titel)
        self.zeile.set_tooltip_text("")
        for w in (self.prozent, self.antworten, self.knopf, self.balken):
            w.set_visible(False)
        mehr = Gtk.Button(label=tr("Details"), valign=Gtk.Align.CENTER)
        mehr.connect("clicked", lambda _k: self._details(titel, inhalt))
        zu = Gtk.Button(icon_name="window-close-symbolic", tooltip_text=tr("Schließen"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        zu.connect("clicked", lambda _k: self.weg())
        self.oben.append(mehr)
        self.oben.append(zu)
        self.fenster.bescheid(self.server, f"{self.titel}: {titel}", inhalt)

    def _details(self, titel, inhalt):
        d = Adw.AlertDialog(heading=titel, body=inhalt)
        d.add_response("ok", tr("OK"))
        d.present(self.fenster)

    def weg(self):
        self.offen = False
        if self.get_parent():
            self.get_parent().remove(self)


# --- Der Reiter ---
class Sicherungsseite(Gtk.ScrolledWindow):
    def __init__(self, b, fenster):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.b, self.fenster, self.merk = b, fenster, fenster.merkzettel
        self.vorschlaege, self._lade, self._baut = [], 0, False
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        self.set_child(Adw.Clamp(child=box, maximum_size=860))

        oben = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.knopf = Gtk.Button(label=tr("Jetzt sichern"), css_classes=["pill", "suggested-action"], halign=Gtk.Align.START)
        self.knopf.connect("clicked", lambda _k: self.sichern())
        self.stand = text("", "dim-label", wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        oben.append(self.knopf)
        oben.append(self.stand)
        box.append(oben)

        g = Adw.PreferencesGroup()
        self.ziel_wahl = Adw.ComboRow(title=tr("Ziel"), use_markup=False)
        self.ziel_wahl.connect("notify::selected", self._ziel_gewaehlt)
        g.add(self.ziel_wahl)
        box.append(g)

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
        self.ziele_zeigen(False)
        self.zeigen()

    # --- Anzeige ---
    def ziele_zeigen(self, laden=True):
        """Auswahl neu füllen. Der letzte Eintrag legt ein neues Ziel an."""
        self._baut = True
        self._ziele, jetzt = self.merk.ziele, self.merk.ziel(self.b.server)
        # Lange Pfade passen nicht in die Auswahl. Der letzte Teil genügt, solange er eindeutig ist.
        kurz = [z["pfad"].rstrip("/").rsplit("/", 1)[-1] if z["art"] == "ordner" else "" for z in self._ziele]
        namen = [k if k and kurz.count(k) == 1 else tr(self.fenster.ziel_oeffnen(z).titel) for z, k in zip(self._ziele, kurz)]
        self._leer = jetzt is None
        self.ziel_wahl.set_model(Gtk.StringList.new([*([tr("Bitte wählen")] if self._leer else []), *namen, tr("Ziel hinzufügen …")]))
        self.ziel_wahl.set_selected(0 if self._leer else self._ziele.index(jetzt))
        self._baut = False
        if laden:
            self.archive_laden()

    def _ziel_gewaehlt(self, zeile, _p):
        i = zeile.get_selected() - self._leer
        if self._baut or i < 0 or zeile.get_selected() == Gtk.INVALID_LIST_POSITION:
            return
        if i == len(self._ziele):
            GLib.idle_add(lambda: (self.ziele_zeigen(False), self.ziel_neu()) and False)
            return
        self.merk.ziel_setzen(self.b.server, self._ziele[i])
        GLib.idle_add(lambda: self.ziele_zeigen() and False)

    def ziel_neu(self, danach=None):
        """Ziel anlegen und gleich für diesen Server nehmen."""
        def fertig(z):
            self.merk.ziel_setzen(self.b.server, z)
            self.ziele_zeigen()
            if danach:
                danach()
        if self.b.ssh.demo:
            self.fenster.melden(tr("In der Demo sind die Ziele fest eingestellt."))
        else:
            ziel_waehlen(self.fenster, fertig)

    def zeigen(self):
        frei = self.b.status == "online" and not self.b.vorgang
        self.knopf.set_sensitive(frei and bool(self.merk.ordner(self.b.server)))
        self.aus_knopf.set_sensitive(frei)
        self.archive.set_sensitive(not self.b.vorgang)
        self.ziel_wahl.set_sensitive(not self.b.vorgang)
        z = self.merk.zuletzt(self.b.server)
        self.stand.set_label((tr("Letzte Sicherung von diesem Gerät aus: {}.").format(_wann(z)) if z else tr("Von diesem Gerät aus noch nie gesichert."))
                             + " " + tr("Kleeblatt sichert nur, wenn du auf den Knopf klickst."))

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
        ziel = self.fenster.ziel(self.b.server)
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
    def _lauf(self, titel, vorgang, tun, fertig, archiv=None):
        """tun(lauf, leiste) läuft im Hintergrund, fertig(r) gibt (Titel, Text) zurück.

        Dieser Server ist so lange für Updates, Neustart und Ähnliches gesperrt, alle anderen bleiben bedienbar.
        """
        b, f = self.b, self.fenster
        lauf = Lauf()
        leiste = Leiste(f, b.server, titel, lauf)
        lauf.bestaetigen = lambda t: leiste.fragen(lambda antwort: self._trotzdem(t, antwort))
        f.leiste_dazu(leiste)
        f.benutzt.add(archiv)
        f._vorgang(b, vorgang)
        f.laeufe.add(lauf)
        f.wach_halten(True)

        def ende(r, fehler):
            f.laeufe.discard(lauf)
            f.benutzt.discard(archiv)
            f.wach_halten(bool(f.laeufe))
            b.schreibt = False
            f._vorgang(b, "")
            if fehler and not isinstance(fehler, Fehler):
                fehler = tr("Unerwarteter Fehler: {}").format(fehler)
            if getattr(fehler, "art", "") == "abbruch":
                leiste.weg()
                f.melden(str(fehler))
            else:
                leiste.ergebnis(*((tr("Hat nicht geklappt"), str(fehler)) if fehler else fertig(r)))
            f.lauf_zu_ende(b)
        im_hintergrund(lambda: tun(lauf, leiste), ende)

    def _trotzdem(self, inhalt, antwort):
        d = Adw.AlertDialog(heading=tr("Der Platz könnte nicht reichen"), body=inhalt)
        d.add_response("nein", tr("Abbrechen"))
        d.add_response("ja", tr("Trotzdem versuchen"))
        d.set_default_response("nein")
        d.set_close_response("nein")
        d.connect("response", lambda _d, r: antwort(r == "ja"))
        d.present(self.fenster)

    def sichern(self):
        ziel = self.fenster.ziel(self.b.server)
        if not ziel:
            if self.merk.ziele:
                self.fenster.melden(tr("Wähle zuerst ein Ziel."))
            else:
                self.ziel_neu(self.sichern)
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
            t = tr("{} Dateien ({}) sind als {} verschlüsselt gespeichert. Das Archiv wurde vorher vollständig geprüft.").format(
                e.inhalt.dateien, groesse(e.inhalt.bytes), groesse(e.groesse))
            if e.geaendert:
                t += "\n\n" + tr("Einige Dateien haben sich während der Sicherung geändert und können darin einen Zwischenstand haben. "
                                 "Für einen sauberen Stand die betroffenen Dienste oder Spielserver vorher anhalten.")
            if e.hinweis_fehlt:
                t += "\n\n" + tr("Der Passwort-Hinweis ließ sich nicht daneben ablegen.")
            return tr("Sicherung fertig"), t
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
        ziel = self.fenster.ziel(self.b.server)
        self._wiederherstellen(f"{a.server}, {_wann(a.zeit)}", lambda lauf, tun: sicherung.holen(ziel, a.name, lauf, tun),
                               lambda: ziel.hinweis_lesen(a.name) if a.hinweis else "", a.name)

    def _wiederherstellen(self, titel, beschaffen, hinweis_holen, archiv=None):
        b, f = self.b, self.fenster
        if b.vorgang:
            return

        def tun(lauf, leiste):
            def mit_datei(datei):
                def fragen():
                    h = hinweis_holen()
                    return leiste.fragen(lambda antwort: passwort_fragen(f, False, antwort, h))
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
                frei = b.ssh.ausfuehren(b.server, sicherung.skript_frei()).strip()
                knapp = tr("Achtung: Auf dem Server sind nur {} frei.").format(groesse(int(frei) * 1024)) \
                    if frei.isdecimal() and int(frei) * 1024 < inhalt.bytes else ""
                wahl = leiste.fragen(lambda antwort: self._auswahl(titel, inhalt, neben, knapp, antwort))
                if not wahl:
                    raise sicherung.Abbruch
                ordner, daneben = wahl
                lauf.pruefen()
                b.schreibt = True
                leiste.festhalten()
                sicherung.wiederherstellen(b.ssh, b.server, datei, passwort, inhalt, ordner, neben if daneben else "", lauf)
                return ordner, neben if daneben else ""
            return beschaffen(lauf, mit_datei)

        def fertig(r):
            ordner, neben = r
            return tr("Wiederhergestellt"), (tr("Alles liegt auf „{}“ unter {}.").format(b.server.name, neben) if neben else
                                             tr("Auf „{}“ zurückgespielt: {}. Starte die Dienste neu, die diese Ordner benutzen.").format(
                               b.server.name, ", ".join("/" + o for o in ordner)))
        self._lauf(tr("„{}“ wiederherstellen").format(b.server.name), tr("Stellt wieder her …"), tun, fertig, archiv)

    def _auswahl(self, titel, inhalt, neben, knapp, antwort):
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
                                titel, inhalt.dateien, groesse(inhalt.bytes)) + (f"\n{knapp}" if knapp else ""))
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
        ziel = self.fenster.ziel(self.b.server)
        if a.name in self.fenster.benutzt:
            self.fenster.melden(tr("Aus dieser Sicherung wird gerade wiederhergestellt."))
            return

        def ja():
            im_hintergrund(lambda: ziel.loeschen(a.name),
                           lambda _r, fehler: (self.fenster.melden(str(fehler) if fehler else tr("Sicherung gelöscht.")), self.archive_laden()))
        self.fenster._fragen(tr("Sicherung löschen?"), tr("{}, {}. Sie landet im Papierkorb des Ziels und belegt dort Platz, bis er geleert wird.").format(
            f"{a.server}, {_wann(a.zeit)}", groesse(a.groesse)), tr("Löschen"), ja, True)
