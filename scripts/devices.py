"""Draw the same two-device state illustration at 3× for GTK, SwiftUI and WPF."""
import cairo
import math
import random
from pathlib import Path

assets = Path(__file__).resolve().parent.parent / 'assets'


def color(code):
    return tuple(int(code[i:i+2],16)/255 for i in (0,2,4))


def solid(s,a=1):
    c.set_source_rgba(*color(s),a)


def gradient(x,y,u,v,*colors):
    g=cairo.LinearGradient(x,y,u,v)
    for i,s in enumerate(colors):
        g.add_color_stop_rgb(i/(len(colors)-1),*color(s))
    c.set_source(g)


def rect(x,y,w,h,r):
    c.new_path()
    for i,(a,b) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):
        c.arc(a,b,r,(i-1)*math.pi/2,i*math.pi/2)
    c.close_path()


def shadow(x,y,w,h):
    c.save()
    c.translate(x,y)
    c.scale(w,h)
    g=cairo.RadialGradient(0,0,0,0,0,1)
    for p,a in [(0,.32),(.55,.11),(1,0)]:
        g.add_color_stop_rgba(p,.025,.06,.1,a)
    c.set_source(g)
    c.paint()
    c.restore()


def panorama():
    # Shared landscape in 200 x 112 coordinates. Phone uses a portrait crop.
    gradient(0,0,0,74,'237abb','69c3e6','b4e4ed','ffdfab','ff975e')
    c.paint()
    sun=cairo.RadialGradient(104,51,5,104,51,52)
    sun.add_color_stop_rgba(0,1,.96,.72,.94)
    sun.add_color_stop_rgba(1,1,.68,.29,0)
    c.set_source(sun)
    c.paint()
    solid('fffee3')
    c.arc(104,51,10.8,0,math.tau)
    c.fill()
    randomizer=random.Random(786)
    for index,(shade,points) in enumerate([
        ('fb996c',[(0,43),(32,39),(51,54),(65,50),(92,63),(112,66),(135,54),(143,56),(175,41),(200,36)]),
        ('b65b5c',[(0,46),(25,51),(40,48),(64,59),(80,61),(100,69),(116,69),(140,61),(151,60),(183,43),(200,47)]),
        ('673f60',[(0,34),(23,52),(43,56),(63,65),(79,69),(108,75),(135,66),(152,63),(170,55),(188,50),(200,44)]),
        ('263657',[(0,48),(9,56),(29,59),(41,66),(56,68),(73,73),(112,82),(147,69),(172,66),(189,58),(200,51)])]):
        c.move_to(-1,90)
        for (x,y),(u,v) in zip(points,points[1:]):
            for j in range(x,u):
                c.line_to(j,y+(v-y)*(j-x)/(u-x)+randomizer.uniform(-.8,.8))
        c.line_to(201,points[-1][1])
        c.line_to(201,92)
        c.close_path()
        solid(shade)
        c.fill()
    gradient(0,71,0,113,'ffb275','d78d7c','637fa4','15547a','083959')
    c.rectangle(0,71,201,44)
    c.fill()
    for i in range(210):
        y=randomizer.uniform(71,111)
        x=randomizer.gauss(104,4+(y-71)*.28)
        solid('fff5c9',randomizer.uniform(.13,.7)*(112-y)/41)
        c.rectangle(x,y,randomizer.uniform(1,10),.6)
        c.fill()
    for shade,pts in [('12344e',[(0,60),(22,68),(58,77),(86,80),(0,82)]),
                      ('0f2d44',[(200,63),(187,72),(146,80),(127,85),(200,86)]),
                      ('07263a',[(0,79),(33,86),(62,96),(84,99),(0,106)]),
                      ('081f30',[(200,77),(163,92),(146,101),(107,113),(200,114)])]:
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.close_path()
        solid(shade)
        c.fill()


def device(x,y,w,h,r,edge,dark=False,phone=False):
    rect(x,y,w,h,r)
    gradient(x,y,x+w*.2,y+h,'999fa3','f4f4f4','545b61','abb0b5','70777e')
    c.fill()
    rect(x+1,y+1,w-2,h-2,r-1)
    solid('0d1015')
    c.fill()
    c.save()
    rect(x+edge,y+edge,w-2*edge,h-2*edge,r-edge)
    c.clip()
    if dark:
        gradient(x,y,x+w*.59,y+h,'202329','0c0e12','07090c')
        c.paint()
        c.move_to(x,y)
        c.line_to(x+w*.72,y)
        c.line_to(x+w*.35,y+h)
        c.line_to(x,y+h)
        solid('ffffff',.036)
        c.fill()
    else:
        c.translate(x+w/2,y+edge)
        factor=(h-2*edge)/112
        c.scale(factor if phone else (w-2*edge)/200,factor)
        c.translate(-104 if phone else -100,0)
        panorama()
    c.restore()
    if phone:
        rect(x+w/2-8,y+5,16,4,2)
        solid('090a0d')
        c.fill()
        rect(x+w/2-8,y+h-7,16,1.3,.65)
        solid('ffffff',.9)
        c.fill()


def draw(black):
    shadow(134,164,102,7)
    rect(105,127,50,35,3)
    gradient(0,133,0,162,'494f55','8f969d','c4c9ce','e0e4e7','a9aeb4')
    c.fill()
    rect(86,159,88,5,2.5)
    gradient(0,159,0,164,'eceff3','bdc4c9','90969c')
    c.fill()
    device(18,7,224,130,10,5,black)
    shadow(235,166,46,6)
    for i in range(10,0,-1):
        rect(206-i,61-i,55+i*2,102+i*2,11+i)
        solid('070d18',.024)
        c.fill()
    device(208,58,54,109,10,3,phone=True)


if __name__=='__main__':
    for on in (False,True):
        surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,840,528)
        c=cairo.Context(surface)
        c.scale(3,3)
        draw(on)
        surface.write_to_png(str(assets/('private.png' if on else 'visible.png')))
