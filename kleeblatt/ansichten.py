"""Die Karte in der Übersicht und die Seite eines einzelnen Servers."""
from gi.repository import Adw, Gio, GObject, Gtk, Pango

from . import auswertung, skripte
from .auswertung import dauer, groesse
from .bausteine import Messbalken, Verlauf, leeren, marke, text
from .waechter import im_hintergrund

STATUS = {"verbinde": "Verbinde …", "online": "Online", "offline": "Nicht erreichbar", "fehler": "Problem"}


def rate(w):
    return "–" if w is None else groesse(w, "/s")


def marken(b):
    """Alles, was Aufmerksamkeit braucht: [(Text, Art)]"""
    if b.vorgang:
        return [(b.vorgang, "")]
    s = b.system
    if b.status != "online" or not s:
        return []
    m = []
    if s.updates:
        n, sicher = len(s.updates), sum(u.sicherheit for u in s.updates)
        m.append((f"{n} Update{'s' if n != 1 else ''}" + (f", {sicher} Sicherheit" if sicher else ""),
                  "warnung" if sicher else ""))
    if s.neustart:
        m.append(("Neustart nötig", "warnung"))
    if s.fehler:
        m.append((f"{len(s.fehler)} Dienst{'e' if len(s.fehler) != 1 else ''} fehlgeschlagen", "schlecht"))
    if s.internet == -1:
        m.append(("Kein Ping ins Internet", "warnung"))
    return m or [("Alles aktuell", "")]


class Karte(Gtk.Button):
    def __init__(self, b, oeffnen):
        super().__init__(css_classes=["card", "karte"], width_request=300)
        self.b = b
        self.connect("clicked", lambda _k: oeffnen(b))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        kopf = Gtk.Box(spacing=10)
        self.punkt = Gtk.Box(css_classes=["punkt"], valign=Gtk.Align.CENTER)
        self.weg = text("", "caption", "dim-label", "numeric")
        kopf.append(self.punkt)
        kopf.append(text(b.server.name, "title-4", hexpand=True))
        kopf.append(self.weg)
        self.zeile = text("", "caption", "dim-label")
        self.werte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.cpu, self.ram, self.platte = Messbalken("CPU"), Messbalken("RAM"), Messbalken("Speicher")
        for w in (self.cpu, self.ram, self.platte):
            self.werte.append(w)
        self.netz = text("", "caption", "numeric", "dim-label")
        self.werte.append(self.netz)
        self.meldung = text("", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, ellipsize=0, max_width_chars=34, valign=Gtk.Align.START, vexpand=True)
        self.marken = Adw.WrapBox(child_spacing=6, line_spacing=6)
        for w in (kopf, self.zeile, self.werte, self.meldung, self.marken):
            box.append(w)
        self.set_child(box)
        self._verbindung = b.connect("neu", lambda _b: self.zeigen())
        self.zeigen()

    def loesen(self):
        self.b.disconnect(self._verbindung)

    def zeigen(self):
        b, m = self.b, self.b.metriken
        self.punkt.set_css_classes(["punkt", b.status])
        online = b.status == "online"
        self.weg.set_label(f"{b.weg[1]} · {b.weg[0]:.0f} ms" if online and b.weg else "")
        self.zeile.set_label(b.system.os if online and b.system else STATUS[b.status])
        self.werte.set_visible(online)
        self.meldung.set_visible(not online)
        self.meldung.set_label(b.meldung)
        if online and m:
            self.cpu.setzen(m.cpu)
            self.ram.setzen(m.ram)
            self.platte.setzen(m.platte)
            self.netz.set_label(f"↓ {rate(m.runter)}   ↑ {rate(m.hoch)}")
        leeren(self.marken)
        for t, art in marken(b):
            self.marken.append(marke(t, art))


class Eintrag(GObject.Object):
    def __init__(self, name, version, unter, rechts):
        super().__init__()
        self.name, self.version, self.unter, self.rechts = name, version, unter, rechts
        self.suche = f"{name} {unter}".lower()


class Suchliste(Gtk.Box):
    """Durchsuchbare Liste, die auch mit einigen Tausend Paketen flott bleibt."""
    def __init__(self, hinweis):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_start=18, margin_end=18)
        self.modell = Gio.ListStore(item_type=Eintrag)
        self.filter = Gtk.CustomFilter.new(lambda e: self.begriff in e.suche)
        self.begriff = ""
        gefiltert = Gtk.FilterListModel(model=self.modell, filter=self.filter)
        feld = Gtk.SearchEntry(placeholder_text=hinweis, hexpand=True)
        feld.connect("search-changed", self._suchen)
        self.zahl = text("", "dim-label", "numeric")
        kopf = Gtk.Box(spacing=12)
        kopf.append(feld)
        kopf.append(self.zahl)
        gefiltert.connect("items-changed", lambda *_: self.zahl.set_label(str(gefiltert.get_n_items())))
        fabrik = Gtk.SignalListItemFactory()
        fabrik.connect("setup", self._bauen)
        fabrik.connect("bind", self._fuellen)
        liste = Gtk.ListView(model=Gtk.NoSelection(model=gefiltert), factory=fabrik, show_separators=True,
                             css_classes=["card"])
        self.stapel = Gtk.Stack(vexpand=True)
        self.stapel.add_named(Adw.Spinner(), "laden")
        self.stapel.add_named(Gtk.ScrolledWindow(child=liste, margin_bottom=18), "liste")
        self.fehler = Adw.StatusPage(icon_name="dialog-warning-symbolic", title="Nicht geladen")
        self.stapel.add_named(self.fehler, "fehler")
        self.append(kopf)
        self.append(self.stapel)

    def _suchen(self, feld):
        self.begriff = feld.get_text().lower()
        self.filter.changed(Gtk.FilterChange.DIFFERENT)

    def _bauen(self, _f, zelle):
        zeile = Gtk.Box(spacing=12, margin_top=8, margin_bottom=8, margin_start=12, margin_end=12)
        links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        links.append(text())
        links.append(text("", "caption", "dim-label"))
        zeile.append(links)
        zeile.append(text("", "caption", "numeric", max_width_chars=32))
        zeile.append(text("", "caption", "dim-label", "numeric", xalign=1, width_chars=12))
        zelle.set_child(zeile)

    def _fuellen(self, _f, zelle):
        e, links = zelle.get_item(), zelle.get_child().get_first_child()
        links.get_first_child().set_label(e.name)
        links.get_last_child().set_label(e.unter)
        version = links.get_next_sibling()
        version.set_label(e.version)
        version.get_next_sibling().set_label(e.rechts)

    def setzen(self, eintraege, fehler=None):
        if fehler:
            self.fehler.set_description(str(fehler))
            self.stapel.set_visible_child_name("fehler")
            return
        self.modell.splice(0, self.modell.get_n_items(), eintraege)
        self.zahl.set_label(str(len(eintraege)))
        self.stapel.set_visible_child_name("liste")


def eigenschaft(titel):
    return Adw.ActionRow(title=titel, css_classes=["property"], subtitle_selectable=True, use_markup=False)


class ServerSeite(Adw.NavigationPage):
    def __init__(self, b, fenster):
        super().__init__(title=b.server.name)
        self.b, self.fenster, self._geladen = b, fenster, set()
        self._updates_stand = None
        self.reiter = Adw.ViewStack()
        self.reiter.add_titled_with_icon(self._uebersicht(), "uebersicht", "Übersicht", "computer-symbolic")
        self.updates_reiter = self.reiter.add_titled_with_icon(self._updates(), "updates", "Updates",
                                                               "software-update-available-symbolic")
        self.software, self.dienste = Suchliste("Paket suchen"), Suchliste("Dienst suchen")
        self.reiter.add_titled_with_icon(self.software, "software", "Software", "view-list-symbolic")
        self.reiter.add_titled_with_icon(self.dienste, "dienste", "Dienste", "emblem-system-symbolic")
        self.reiter.connect("notify::visible-child-name", lambda *_: self._listen_laden())

        kopf = Adw.HeaderBar(title_widget=Adw.ViewSwitcher(stack=self.reiter, policy=Adw.ViewSwitcherPolicy.WIDE))
        menue = Gio.Menu()
        menue.append("Terminal öffnen", "server.terminal")
        menue.append("Bearbeiten …", "server.bearbeiten")
        menue.append("Entfernen …", "server.entfernen")
        self.aus = Gtk.Button(icon_name="system-reboot-symbolic", tooltip_text="Server neu starten")
        self.aus.connect("clicked", lambda _b: fenster.neustart_fragen(b))
        frisch = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Neu abfragen")
        frisch.connect("clicked", lambda _b: self.auffrischen())
        kopf.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menue, tooltip_text="Menü"))
        kopf.pack_end(self.aus)
        kopf.pack_end(frisch)
        gruppe = Gio.SimpleActionGroup()
        for name, tun in (("terminal", fenster.terminal), ("bearbeiten", fenster.bearbeiten), ("entfernen", fenster.entfernen)):
            a = Gio.SimpleAction(name=name)
            a.connect("activate", lambda _a, _p, tun=tun: tun(b))
            gruppe.add_action(a)
        self.insert_action_group("server", gruppe)

        self.banner = Adw.Banner(button_label="Terminal öffnen")
        self.banner.connect("button-clicked", lambda _b: fenster.terminal(b))
        ansicht = Adw.ToolbarView(content=self.reiter)
        ansicht.add_top_bar(kopf)
        ansicht.add_top_bar(self.banner)
        self.set_child(ansicht)
        self._verbindung = b.connect("neu", lambda _b: self.zeigen())
        self.connect("hidden", self._weg)
        self.zeigen()

    def _weg(self, _s):
        if self._verbindung:
            self.b.disconnect(self._verbindung)
            self._verbindung = None

    # --- Übersicht ---
    def _uebersicht(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=24,
                      margin_start=18, margin_end=18)
        gitter = Gtk.Grid(column_spacing=12, row_spacing=12, column_homogeneous=True)
        self.kurven = {"cpu": Verlauf("CPU", lambda w: f"{w:.0f} %", 100), "ram": Verlauf("RAM", lambda w: f"{w:.0f} %", 100),
                       "runter": Verlauf("Empfang ↓", rate), "hoch": Verlauf("Versand ↑", rate)}
        for i, k in enumerate(self.kurven.values()):
            gitter.attach(k, i % 2, i // 2, 1, 1)
        box.append(gitter)
        self.platten = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, css_classes=["card", "karte"])
        box.append(self.platten)
        g = Adw.PreferencesGroup(title="System")
        self.zeilen = {k: eigenschaft(k) for k in
                       ("Betriebssystem", "Kernel", "Laufzeit", "Last", "RAM", "Verbindung zu diesem Gerät",
                        "Internet vom Server aus", "Neustart", "Fehlgeschlagene Dienste")}
        for z in self.zeilen.values():
            g.add(z)
        box.append(g)
        return Gtk.ScrolledWindow(child=Adw.Clamp(child=box, maximum_size=860), hscrollbar_policy=Gtk.PolicyType.NEVER)

    # --- Updates ---
    def _updates(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=24,
                      margin_start=18, margin_end=18)
        knoepfe = Adw.WrapBox(child_spacing=8, line_spacing=8)
        self.knoepfe = {}
        for name, titel, hilfe, art in (
                ("upgrade", "Updates installieren", "apt-get upgrade: entfernt keine Pakete", "suggested-action"),
                ("voll", "Updates mit Paket-Entfernung", "apt-get full-upgrade: entfernt Pakete, wenn ein Update das verlangt", ""),
                ("listen", "Nach Updates suchen", "apt-get update: lädt die Paketlisten neu", "")):
            k = Gtk.Button(label=titel, tooltip_text=hilfe, css_classes=["pill", *([art] if art else [])])
            k.connect("clicked", lambda _k, name=name: self.fenster.apt(self.b, name))
            knoepfe.append(k)
            self.knoepfe[name] = k
        self.hinweise = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.neustart_zeile = Adw.ActionRow(title="Neustart nötig", use_markup=False)
        self.neustart_knopf = Gtk.Button(label="Neu starten …", valign=Gtk.Align.CENTER)
        self.neustart_knopf.connect("clicked", lambda _k: self.fenster.neustart_fragen(self.b))
        self.neustart_zeile.add_suffix(self.neustart_knopf)
        self.release_zeile = Adw.ActionRow(use_markup=False, subtitle=(
            "Neue Hauptversion, kein normales Update. Kleeblatt installiert sie nicht. Vor dem Umstieg ein Backup machen "
            "und prüfen, ob deine Dienste die neue Version unterstützen."))
        self.hinweise.append(self.neustart_zeile)
        self.hinweise.append(self.release_zeile)
        box.append(self.hinweise)
        box.append(knoepfe)
        self.update_info = text("", "dim-label", wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        box.append(self.update_info)
        self.update_liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        box.append(self.update_liste)
        return Gtk.ScrolledWindow(child=Adw.Clamp(child=box, maximum_size=860), hscrollbar_policy=Gtk.PolicyType.NEVER)

    def auffrischen(self):
        self.b.auffrischen()
        self._geladen.clear()
        self._listen_laden()

    def _listen_laden(self):
        name = self.reiter.get_visible_child_name()
        if name not in ("software", "dienste") or name in self._geladen:
            return
        self._geladen.add(name)
        ssh, server = self.b.ssh, self.b.server
        neu = {u.name for u in self.b.system.updates} if self.b.system else set()

        def software():
            return [Eintrag(n, v, t, "Update da" if n.split(":")[0] in neu else groesse(g) if ok else "Unvollständig")
                    for n, v, g, t, ok in auswertung.software(ssh.ausfuehren(server, skripte.SOFTWARE))]

        def dienste():
            worte = {"active": "Aktiv", "failed": "Fehlgeschlagen", "inactive": "Inaktiv", "activating": "Startet"}
            return [Eintrag(n, d, t, worte.get(a, a))
                    for n, a, d, t in auswertung.dienste(ssh.ausfuehren(server, skripte.DIENSTE))]

        def fertig(liste, fehler):
            if fehler:
                self._geladen.discard(name)
            getattr(self, name).setzen(liste, fehler)
        im_hintergrund(software if name == "software" else dienste, fertig)

    def zeigen(self):
        b, m, s = self.b, self.b.metriken, self.b.system
        online = b.status == "online"
        self.banner.set_revealed(b.status in ("offline", "fehler"))
        self.banner.set_title(b.meldung)
        self.banner.set_button_label("Terminal öffnen" if b.fehlerart in ("hostkey", "schluessel") else None)
        frei = online and not b.vorgang
        self.aus.set_sensitive(frei)
        self.neustart_knopf.set_sensitive(frei)
        for name, k in self.knoepfe.items():
            k.set_sensitive(frei and (name == "listen" or bool(s and s.updates)))
        for k, kurve in self.kurven.items():
            kurve.setzen(b.verlauf[k])
        z = self.zeilen
        if m:
            leeren(self.platten)
            self.platten.append(text("Speicher", "heading"))
            for ort, typ, gesamt, belegt, prozent in m.platten:
                p = Messbalken(f"{ort}  ({typ})")
                p.setzen(prozent, f"{groesse(belegt)} von {groesse(gesamt)} · {prozent:.0f} %")
                self.platten.append(p)
            z["Laufzeit"].set_subtitle(dauer(m.laufzeit))
            z["Last"].set_subtitle(f"{m.last} (1, 5, 15 Min.) bei {m.kerne} Kernen")
            swap = f", Swap {groesse(m.swap_belegt)} von {groesse(m.swap_gesamt)}" if m.swap_gesamt else ""
            z["RAM"].set_subtitle(f"{groesse(m.ram_belegt)} von {groesse(m.ram_gesamt)}{swap}")
        self.platten.set_visible(bool(m))
        z["Verbindung zu diesem Gerät"].set_subtitle(
            STATUS[b.status] if not online else f"{b.weg[1]}, {b.weg[0]:.1f} ms".replace(".", ",") if b.weg else "Über Zwischenserver")
        if s:
            z["Betriebssystem"].set_subtitle(s.os)
            z["Kernel"].set_subtitle(f"{s.kernel} ({s.arch})")
            z["Internet vom Server aus"].set_subtitle(
                "Nicht messbar, ping fehlt" if s.internet is None else "Keine Antwort auf Ping" if s.internet < 0
                else f"Erreichbar, {s.internet:.1f} ms".replace(".", ","))
            z["Neustart"].set_subtitle(s.neustart or "Nicht nötig")
            z["Fehlgeschlagene Dienste"].set_subtitle(", ".join(s.fehler) or "Keine")
            if s is not self._updates_stand:
                self._updates_stand = s
                self._updates_zeigen(s)

    def _updates_zeigen(self, s):
        self.updates_reiter.set_badge_number(len(s.updates))
        stand = f"Paketlisten zuletzt geladen vor {dauer(s.listenalter).rstrip('.')}." if s.listenalter is not None else \
            "Die Paketlisten wurden noch nie geladen."
        gehalten = f" Zurückgehalten: {', '.join(s.gehalten)}." if s.gehalten else ""
        erklaerung = (f"\nBeide Update-Knöpfe bleiben bei {s.os}. Der mit Paket-Entfernung ist nur nötig, wenn nach "
                      "„Updates installieren“ noch etwas offen bleibt.") if s.updates else ""
        self.update_info.set_label(("" if s.updates else "Alles installiert, keine Updates offen. ") + stand + gehalten + erklaerung)
        self.neustart_zeile.set_visible(bool(s.neustart))
        self.neustart_zeile.set_subtitle(s.neustart)
        self.release_zeile.set_visible(bool(s.release))
        self.release_zeile.set_title(f"Ubuntu {s.release} ist verfügbar")
        self.hinweise.set_visible(bool(s.neustart or s.release))
        leeren(self.update_liste)
        self.update_liste.set_visible(bool(s.updates))
        for u in s.updates:
            z = Adw.ActionRow(title=u.name, subtitle=f"{u.alt} → {u.neu}", use_markup=False)
            if u.sicherheit:
                m = marke("Sicherheit", "warnung")
                m.set_valign(Gtk.Align.CENTER)
                z.add_suffix(m)
            self.update_liste.append(z)
