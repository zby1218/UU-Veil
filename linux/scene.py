"""Only the local panel changes. Stop ticking once its shade reaches the edge."""
from pathlib import Path
import cairo
import gi

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

ASSETS = Path(__file__).resolve().parent
if not (ASSETS / 'visible.png').is_file():
    ASSETS = ASSETS.parent / 'assets'


class Scene(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.set_size_request(280, 176)
        self.get_accessible().set_name('本地显示器与远程手机的画面示意')
        self.on = None
        self.alpha = 0.0
        self.anim = 0
        self.layers = [cairo.ImageSurface.create_from_png(str(ASSETS / name))
                       for name in ('visible.png', 'private.png')]
        self.connect('draw', self.paint)
        self.connect('unmap', self.finish)

    def finish(self, *_):
        if self.anim:
            self.remove_tick_callback(self.anim)
            self.anim = 0
        self.alpha = float(bool(self.on))
        self.queue_draw()

    def set_state(self, on):
        if on == self.on:
            return
        start = self.alpha
        first = self.on is None
        self.on = on
        if first or not self.get_mapped() or not self.get_settings().get_property('gtk-enable-animations'):
            self.finish()
            return
        if self.anim:
            self.remove_tick_callback(self.anim)
        t0 = self.get_frame_clock().get_frame_time()

        def animate(widget, clock):
            t = max(0, min(1, (clock.get_frame_time() - t0) / 340000))
            self.alpha = start + (float(on) - start) * (1 - (1-t)**3)
            self.queue_draw()
            if t >= 1:
                self.anim = 0
                return False
            return True

        self.anim = self.add_tick_callback(animate)

    def paint(self, widget, c):
        c.translate((self.get_allocated_width()-280)/2, 0)
        c.scale(1/3, 1/3)
        c.set_source_surface(self.layers[int(self.alpha == 1)])
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
        if 0 < self.alpha < 1:
            c.rectangle(22*3, 11*3, 216*3, 122*3*self.alpha)
            c.clip()
            c.set_source_surface(self.layers[1])
            c.get_source().set_filter(cairo.FILTER_BEST)
            c.paint()
