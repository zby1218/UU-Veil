"""Build desktop icon formats from the original vector, with librsvg."""
import io,struct,pathlib,gi,cairo
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
assets=pathlib.Path(__file__).resolve().parent.parent/'assets'
icon=Rsvg.Handle.new_from_file(str(assets/'veil.svg'))
def png(size):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size)
    ctx=cairo.Context(s)
    view=Rsvg.Rectangle()
    view.width=view.height=size
    icon.render_document(ctx,view)
    out=io.BytesIO()
    s.write_to_png(out)
    return out.getvalue()
sizes=[16,24,32,48,64,128,256]
info=struct.pack('<HHH',0,1,len(sizes))
data=b''
for size in sizes:
    p=png(size)
    info+=struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(p),6+16*len(sizes)+len(data))
    data+=p
(assets/'veil.ico').write_bytes(info+data)
(assets/'veil.png').write_bytes(png(1024))
