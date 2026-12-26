"""Kleine Bedienelemente: Messbalken, Verlauf, Statuspunkt."""
import time

from gi.repository import Adw, Gtk, Pango

from .i18n import tr

CSS = """
.karte { padding: 16px; }
.punkt { min-width: 10px; min-height: 10px; border-radius: 5px; background: alpha(currentColor, .35); }
.punkt.online { background: var(--success-bg-color); }
.punkt.offline { background: var(--error-bg-color); }
.punkt.fehler { background: var(--warning-bg-color); }
.marke { padding: 2px 10px; border-radius: 99px; font-size: .85em; background: alpha(currentColor, .08); }
.marke.warnung { background: alpha(var(--warning-bg-color), .28); }
.marke.schlecht { background: alpha(var(--error-bg-color), .22); }
progressbar.voll > trough > progress { background: var(--warning-bg-color); }
progressbar.kritisch > trough > progress { background: var(--error-bg-color); }
.leiste { padding: 8px 12px; border-top: 1px solid alpha(currentColor, .15); }
.protokoll { padding: 12px; font-size: .9em; }
"""


def text(inhalt="", *klassen, **kw):
    kw.setdefault("xalign", 0)
    kw.setdefault("ellipsize", Pango.EllipsizeMode.END)
    return Gtk.Label(label=inhalt, css_classes=list(klassen), **kw)


def marke(inhalt, art=""):
    return Gtk.Label(label=inhalt, css_classes=["marke", art] if art else ["marke"])


def leeren(box):
    while k := box.get_first_child():
        box.remove(k)


class Messbalken(Gtk.Box):
    """Name links, Wert rechts, Balken darunter. Ab 80 % gelb, ab 92 % rot."""
    def __init__(self, name):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        zeile = Gtk.Box(spacing=12)
        self.name = text(name, "caption", hexpand=True)
        self.wert = text("–", "caption", "numeric", "dim-label")
        zeile.append(self.name)
        zeile.append(self.wert)
        self.balken = Gtk.ProgressBar()
        self.balken.update_property([Gtk.AccessibleProperty.LABEL], [name])
        self.append(zeile)
        self.append(self.balken)

    def setzen(self, prozent, wert=None):
        self.wert.set_label(wert or (f"{prozent:.0f} %" if prozent is not None else "–"))
        p = prozent or 0
        self.balken.set_fraction(min(1, p / 100))
        for k, an in (("kritisch", p >= 92), ("voll", 80 <= p < 92)):
            (self.balken.add_css_class if an else self.balken.remove_css_class)(k)


class Verlauf(Gtk.Box):
    """Eine Linie über eine Zeitspanne. Beim Überfahren erscheint der Wert an der Stelle.

    Punkte sind (Unixzeit, Wert). Lücken bleiben Lücken: Da lief Kleeblatt nicht.
    """
    def __init__(self, name, form, hoechstwert=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6, css_classes=["card", "karte"], hexpand=True)
        self.form, self.hoechstwert, self.punkte, self.maus = form, hoechstwert, [], None
        self.spanne, self.luecke, self.bis = 600, 60, time.time()
        kopf = Gtk.Box(spacing=12)
        kopf.append(text(name, "heading", hexpand=True))
        self.wert = text("–", "numeric")
        kopf.append(self.wert)
        self.flaeche = Gtk.DrawingArea(content_height=72, hexpand=True)
        self.flaeche.set_draw_func(self._zeichnen)
        zeiger = Gtk.EventControllerMotion()
        zeiger.connect("motion", lambda _c, x, _y: self._zeigen(x))
        zeiger.connect("leave", lambda _c: self._zeigen(None))
        self.flaeche.add_controller(zeiger)
        self.append(kopf)
        self.append(self.flaeche)

    def setzen(self, punkte, spanne=600, luecke=60):
        self.punkte, self.spanne, self.luecke, self.bis = list(punkte), spanne, luecke, time.time()
        self._zeigen(self.maus)

    def _x(self, t, breite):
        return 3 + (breite - 6) * (1 - (self.bis - t) / self.spanne)

    def _naechster(self, breite):
        return min(self.punkte, key=lambda p: abs(self._x(p[0], breite) - self.maus))

    def _zeigen(self, x):
        self.maus = x
        if not self.punkte:
            self.wert.set_label("–")
        elif x is None:
            self.wert.set_label(self.form(self.punkte[-1][1]))
        else:
            t, w = self._naechster(self.flaeche.get_width())
            her = max(0, int(self.bis - t))
            if self.spanne > 3600:
                wann = time.strftime("%d.%m. %H:%M", time.localtime(t))
            else:
                wann = tr("vor {} Min.").format(f"{her // 60}:{her % 60:02d}") if her > 2 else tr("jetzt")
            self.wert.set_label(f"{wann}  {self.form(w)}")
        self.flaeche.queue_draw()

    def _zeichnen(self, fl, cr, b, h):
        grau = fl.get_color()
        cr.set_source_rgba(grau.red, grau.green, grau.blue, .15)
        cr.set_line_width(1)
        cr.move_to(0, h - .5)
        cr.line_to(b, h - .5)
        cr.stroke()
        if not self.punkte:
            return
        spitze = self.hoechstwert or max(max(w for _t, w in self.punkte) * 1.15, 1024)
        teile, vorher = [], None
        for t, w in self.punkte:
            if vorher is None or t - vorher > self.luecke:
                teile.append([])
            teile[-1].append((self._x(t, b), h - 3 - min(w, spitze) / spitze * (h - 8)))
            vorher = t
        f = Adw.StyleManager.get_default().get_accent_color_rgba()
        cr.rectangle(0, 0, b, h)
        cr.clip()
        cr.set_line_width(2)
        cr.set_line_join(1)
        cr.set_line_cap(1)
        for xy in teile:
            cr.set_source_rgba(f.red, f.green, f.blue, 1)
            cr.move_to(*xy[0])
            for x, y in xy:
                cr.line_to(x, y)
            cr.stroke_preserve()
            cr.line_to(xy[-1][0], h)
            cr.line_to(xy[0][0], h)
            cr.close_path()
            cr.set_source_rgba(f.red, f.green, f.blue, .12)
            cr.fill()
        if self.maus is not None:
            t, w = self._naechster(b)
            x, y = self._x(t, b), h - 3 - min(w, spitze) / spitze * (h - 8)
            cr.set_source_rgba(grau.red, grau.green, grau.blue, .4)
            cr.set_line_width(1)
            cr.move_to(x, 0)
            cr.line_to(x, h)
            cr.stroke()
            cr.set_source_rgba(f.red, f.green, f.blue, 1)
            cr.arc(x, y, 4, 0, 7)
            cr.fill()
