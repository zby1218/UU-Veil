"""Compose a silent README animation from a 414x564 recording of just the GTK window."""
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
import devices
devices.c=c
c.save()
c.scale(6.3,5.6)
c.translate(-21,36)
devices.panorama()
c.restore()
# Let the upper sky fall away to paper so the functional copy stays legible.
wash=cairo.LinearGradient(0,0,0,495)
for position,alpha in [(0,1),(.36,1),(.72,.94),(.84,.75),(1,0)]:
    wash.add_color_stop_rgba(position,*color('eff4f6',alpha))
c.set_source(wash)
c.paint()
logo=Rsvg.Handle.new_from_file(str(root/'assets/veil.svg'))
r=Rsvg.Rectangle();r.x=68;r.y=56;r.width=66;r.height=66;logo.render_document(c,r)
text(150,54,'Veil',42,'102839')
text(68,153,'本地黑屏',76,'102839')
text(68,248,'远程照常',76,'102839')
text(72,369,'连按两次 Home 恢复显示',26,'19374a',False)
for i in range(26,0,-1):
    devices.rect(618-i,60-i,414+2*i,564+2*i,13+i)
    c.set_source_rgba(.025,.055,.12,.006+(26-i)*.00039)
    c.fill()
with tempfile.TemporaryDirectory() as temp:
    bg=temp+'/bg.png';surface.write_to_png(bg)
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',bg,'-i',sys.argv[1],'-filter_complex',
        '[0:v][1:v]overlay=618:54:eof_action=endall,fps=15,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle', '-loop','0',str(root/'docs/veil.gif')],check=True)
