"""Static vector layers. Only a change of state schedules animation frames."""
import math
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk
import cairo
def rgb(color,opacity=1):
    return (*(int(color[i:i+2],16)/255 for i in (0,2,4)),opacity)
def rounded(c,w,h,r):
    for i,x,y in [(0,w-r,r),(1,w-r,h-r),(2,r,h-r),(3,r,r)]:
        c.arc(x,y,r,(i-1)*math.pi/2,i*math.pi/2)
    c.close_path()

def landscape(c,w,h,dark):
    c.save()
    rounded(c,w,h,26)
    c.clip()
    c.scale(w/420,h/228)
    g=cairo.LinearGradient(0,10,404,222)
    colors=('0c1036','212575','5950bd','a582e0') if dark else ('2147b3','387de5','67baf6','a9efe8')
    for i,p in enumerate(colors):g.add_color_stop_rgb((0,.46,.78,1)[i],*rgb(p)[:3])
    c.set_source(g);c.paint()
    for x,y,r,k,a in [(334,68,150,'aa86ff' if dark else 'b8fbff',.83),(176,202,157,'fba8fa' if dark else '98e4ff',.52)]:
        light=cairo.RadialGradient(x,y,0,x,y,r)
        light.add_color_stop_rgba(0,*rgb(k,a));light.add_color_stop_rgba(1,*rgb(k,0))
        c.set_source(light);c.paint()
    if dark:
        for i,(x,y) in enumerate([(195,26),(212,86),(243,64),(266,16),(311,31),(384,62),(399,37),(270,104),(246,122),(388,117),(291,74),(312,97),(143,107),(233,41),(185,64),(366,23)]):
            c.set_source_rgba(1,1,1,.55+.09*(i%5));c.arc(x,y,1.6 if i%4==0 else .9,0,6.284);c.fill()
    c.save();c.translate(335,69)
    # Translucent concentric glass lip and specular highlight.
    for radius,alpha in [(58,.055),(49,.12),(43,.14)]:
        c.arc(0,0,radius,0,6.284);c.set_source_rgba(1,1,1,alpha);c.fill_preserve()
        shine=cairo.LinearGradient(-25,-35,20,35)
        shine.add_color_stop_rgba(0,1,1,1,.57);shine.add_color_stop_rgba(.5,1,1,1,.05);shine.add_color_stop_rgba(1,1,1,1,.38)
        c.set_source(shine);c.set_line_width(1);c.stroke()
    c.set_source_rgba(1,1,1,.97)
    if dark:
        c.move_to(1,-26);c.curve_to(-34,-23,-31,23,-3,25);c.curve_to(13,27,23,17,25,6);c.curve_to(5,12,-10,-11,1,-26);c.fill()
        c.move_to(16,-25);c.curve_to(17,-16,18,-16,25,-15);c.curve_to(18,-14,17,-13,16,-5);c.curve_to(15,-13,14,-14,7,-15);c.curve_to(14,-16,15,-17,16,-25);c.fill()
    else:
        c.arc(0,0,16,0,6.284);c.fill()
        c.set_line_width(3.8);c.set_line_cap(cairo.LINE_CAP_ROUND)
        for _ in range(8):
            c.move_to(0,23);c.line_to(0,30);c.stroke();c.rotate(math.pi/4)
    c.restore()
    for i,(start,points) in enumerate([(156,(143,222,267,83,420,111)),(147,(115,82,280,214,420,128)),(185,(144,159,267,231,420,151)),(169,(162,236,279,129,420,198))]):
        c.move_to(-2,start);c.curve_to(*points);c.line_to(421,230);c.line_to(-2,230);c.close_path()
        fill=cairo.LinearGradient(50,128,345,229)
        fill.add_color_stop_rgba(0,*rgb(('a0b0ff','6375fa','343b9b','203174')[i] if dark else ('ffffff','b7efff','61a5f1','5079da')[i],.37))
        fill.add_color_stop_rgba(1,*rgb(('efe6ff','929efa','544cc5','373da1')[i] if dark else ('e4fffb','ecffff','92c7fa','66aaff')[i],.82))
        c.set_source(fill);c.fill_preserve();c.set_source_rgba(1,1,1,.23);c.set_line_width(.9);c.stroke()
    shade=cairo.LinearGradient(0,0,262,33)
    shade.add_color_stop_rgba(0,.03,.07,.32,.36)
    shade.add_color_stop_rgba(.64,.06,.11,.45,.26)
    shade.add_color_stop_rgba(1,.05,.08,.48,0)
    c.set_source(shade);c.paint()
    c.restore()

class Scene(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.on=None
        self.alpha=0.0
        self.layers={}
        self.anim=0
        self.connect('draw',self.paint)
    def set_state(self,on):
        if on==self.on:return
        if self.anim:self.remove_tick_callback(self.anim);self.anim=0
        if self.on is None or not self.get_settings().get_property('gtk-enable-animations') or not self.get_mapped():
            self.alpha=float(on)
            self.queue_draw()
        else:
            t0=self.get_frame_clock().get_frame_time()
            start=self.alpha
            def animate(widget,clock):
                t=min(1,(clock.get_frame_time()-t0)/360000)
                self.alpha=start+(float(on)-start)*t*t*(3-2*t)
                self.queue_draw()
                if t>=1:
                    self.anim=0
                    return False
                return True
            self.anim=self.add_tick_callback(animate)
        self.on=on
    def paint(self,widget,c):
        w,h,s=self.get_allocated_width(),self.get_allocated_height(),self.get_scale_factor()
        for dark,a in [(False,1),(True,self.alpha)]:
            if (dark and a==0) or (not dark and self.alpha==1):continue
            k=(w,h,s,dark)
            if k not in self.layers:
                if len(self.layers)>=2:self.layers.clear()
                layer=cairo.ImageSurface(cairo.FORMAT_ARGB32,w*s,h*s);layer.set_device_scale(s,s)
                landscape(cairo.Context(layer),w,h,dark)
                self.layers[k]=layer
            c.set_source_surface(self.layers[k],0,0);c.paint_with_alpha(a)
        return False
