"""Compose a silent README animation from a 458x564 recording of just the GTK window."""
import sys, pathlib, tempfile, subprocess
import cairo,gi
gi.require_version('Rsvg','2.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Rsvg,PangoCairo,Pango
root=pathlib.Path(__file__).resolve().parent.parent
surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,1120,672)
c=cairo.Context(surface)
def color(s,a=1):
    return (*(int(s[i:i+2],16)/255 for i in (0,2,4)),a)
def text(x,y,s,size,hexcolor='ffffff',bold=True):
    layout=PangoCairo.create_layout(c)
    face=Pango.FontDescription.from_string('Noto Sans CJK SC'+(' Bold' if bold else ''))
    face.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(face);layout.set_text(s,-1)
    c.move_to(x,y);c.set_source_rgba(*color(hexcolor));PangoCairo.show_layout(c,layout)
g=cairo.LinearGradient(0,30,1090,655)
for p,col in [(0,'0c1238'),(.48,'172369'),(.85,'4352c8'),(1,'4a9ed9')]:
    g.add_color_stop_rgba(p,*color(col))
c.set_source(g);c.paint()
for x,y,r,rgb in [(752,459,518,'777aff'),(1021,66,345,'37c9ef'),(285,740,455,'626aff')]:
    glow=cairo.RadialGradient(x,y,0,x,y,r)
    glow.add_color_stop_rgba(0,*color(rgb,.83));glow.add_color_stop_rgba(1,*color(rgb,0))
    c.set_source(glow);c.paint()
for i in range(39):
    c.move_to(-5,494+i*6);c.curve_to(416,770-i*3.8,590,320+i*10,1140,354+i*4)
    c.set_source_rgba(*color('bcd8ff',.13));c.set_line_width(1.2);c.stroke()
for i in range(3):
    c.arc(922,210,290+i*24,0,6.284)
    c.set_source_rgba(*color('e0ecff',.09));c.set_line_width(1.5);c.stroke()
logo=Rsvg.Handle.new_from_file(str(root/'assets/veil.svg'))
r=Rsvg.Rectangle();r.x=63;r.y=65;r.width=84;r.height=84;logo.render_document(c,r)
text(161,66,'Veil',50)
text(67,192,'本地黑屏',78)
text(67,291,'远程照常',78,'97e6ff')
text(71,439,'双击 Home 恢复显示',27,'eff6ff',False)
text(70,583,'LINUX    /    X11',19,'c7ddfe')
c.arc(283,601,4,0,6.29);c.set_source_rgba(*color('76f1dc'));c.fill()
text(300,582,'应用窗口实录',19,'c7ddfe')
for i in range(18,0,-1):
    c.rectangle(592-i,54-i,458+2*i,564+2*i)
    c.set_source_rgba(0,.01,.1,.016);c.fill()
with tempfile.TemporaryDirectory() as temp:
    bg=temp+'/bg.png';surface.write_to_png(bg)
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',bg,'-i',sys.argv[1],'-filter_complex',
        '[0:v][1:v]overlay=592:54:eof_action=endall,fps=15,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle', '-loop','0',str(root/'docs/veil.gif')],check=True)
