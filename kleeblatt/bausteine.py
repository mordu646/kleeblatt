"""Kleine Bedienelemente: Messbalken, Verlauf, Statuspunkt."""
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
    """Eine Linie über die letzten Minuten. Beim Überfahren erscheint der Wert an der Stelle."""
    def __init__(self, name, form, hoechstwert=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6, css_classes=["card", "karte"], hexpand=True)
        self.form, self.hoechstwert, self.punkte, self.maus = form, hoechstwert, [], None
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

    def setzen(self, punkte):
        self.punkte = list(punkte)
        self._zeigen(self.maus)

    def _stelle(self, breite):
        n = len(self.punkte)
        return max(0, min(n - 1, round(self.maus / max(1, breite) * (n - 1))))

    def _zeigen(self, x):
        self.maus = x
        if not self.punkte:
            self.wert.set_label("–")
        elif x is None:
            self.wert.set_label(self.form(self.punkte[-1]))
        else:
            i = self._stelle(self.flaeche.get_width())
            her = (len(self.punkte) - 1 - i) * 5
            wann = tr("vor {} Min.").format(f"{her // 60}:{her % 60:02d}") if her else tr("jetzt")
            self.wert.set_label(f"{wann}  {self.form(self.punkte[i])}")
        self.flaeche.queue_draw()

    def _zeichnen(self, fl, cr, b, h):
        grau = fl.get_color()
        cr.set_source_rgba(grau.red, grau.green, grau.blue, .15)
        cr.set_line_width(1)
        cr.move_to(0, h - .5)
        cr.line_to(b, h - .5)
        cr.stroke()
        n = len(self.punkte)
        if n < 2:
            return
        spitze = self.hoechstwert or max(max(self.punkte) * 1.15, 1024)
        xy = [(i * (b - 6) / (n - 1) + 3, h - 3 - p / spitze * (h - 8)) for i, p in enumerate(self.punkte)]
        f = Adw.StyleManager.get_default().get_accent_color_rgba()
        for x, y in xy:
            cr.line_to(x, y)
        cr.set_line_width(2)
        cr.set_line_join(1)
        cr.set_source_rgba(f.red, f.green, f.blue, 1)
        cr.stroke_preserve()
        cr.line_to(xy[-1][0], h)
        cr.line_to(xy[0][0], h)
        cr.close_path()
        cr.set_source_rgba(f.red, f.green, f.blue, .12)
        cr.fill()
        if self.maus is not None:
            x, y = xy[self._stelle(b)]
            cr.set_source_rgba(grau.red, grau.green, grau.blue, .4)
            cr.set_line_width(1)
            cr.move_to(x, 0)
            cr.line_to(x, h)
            cr.stroke()
            cr.set_source_rgba(f.red, f.green, f.blue, 1)
            cr.arc(x, y, 4, 0, 7)
            cr.fill()
