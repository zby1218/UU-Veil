"""Local X11 output control, owned by a per-user systemd service."""
import ctypes as C
import os
import re
import select
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

UNIT = "uu-display-privacy.service"
STATE = Path(os.environ["XDG_RUNTIME_DIR"]) / "uu-display-privacy"
MARK = STATE / "active"
ERROR = STATE / "error"
def current_output():
    lines=run(XR,'--current')
    outputs=re.findall(r'^(\S+) connected (?:primary )?\d+x\d+[+-]\d+[+-]\d+',lines,re.M)
    if len(outputs)!=1: raise RuntimeError('仅支持单个启用的显示器。')
    return outputs[0]
XR = "/usr/bin/xrandr"

def run(*args):
    return subprocess.check_output(args, text=True, env=dict(os.environ,LC_ALL='C'),
                                   stderr=subprocess.STDOUT, timeout=4)

def save(path, value):
    STATE.mkdir(mode=0o700, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(value)
    tmp.replace(path)

def notify(msg):
    address = os.getenv('NOTIFY_SOCKET')
    if address:
        if address[0]=='@': address='\0'+address[1:]
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
            sock.sendto(msg.encode(),address)

I,L,P = C.c_int,C.c_ulong,C.c_void_p
class Resources(C.Structure):
    _fields_=[('time',L),('stamp',L),('count',I),('crtcs',C.POINTER(L))]
class Ramp(C.Structure):
    _fields_=[('size',I)]+[(k,C.POINTER(C.c_ushort)) for k in ('r','g','b')]
class KeyEvent(C.Structure):
    _fields_=[('type',I),('serial',L),('send_event',I),('display',P),
              ('window',L),('root',L),('subwindow',L),('time',L),('x',I),('y',I),
              ('x_root',I),('y_root',I),('state',C.c_uint),('keycode',C.c_uint),
              ('same_screen',I),('padding',L*24)]
def bind(lib,name,ret,*argtypes):
    fn=getattr(lib,name)
    fn.restype,fn.argtypes=ret,argtypes
    return fn

class Screen:
    def __init__(self):
        if os.environ.get('XDG_SESSION_TYPE')!='x11':
            raise RuntimeError('请在 Ubuntu 的 X11 桌面中使用。')
        self.x=x=C.CDLL("libX11.so.6")
        rr=C.CDLL('libXrandr.so.2')
        self.d=bind(x,'XOpenDisplay',P,C.c_char_p)(None)
        if not self.d: raise RuntimeError('无法连接当前显示会话。')
        self.root=bind(x,'XDefaultRootWindow',L,P)(self.d)
        self.resources=bind(rr,'XRRGetScreenResourcesCurrent',C.POINTER(Resources),P,L)
        self.free_res=bind(rr,'XRRFreeScreenResources',None,C.POINTER(Resources))
        self.ramp=bind(rr,'XRRGetCrtcGamma',C.POINTER(Ramp),P,L)
        self.release=bind(rr,'XRRFreeGamma',None,C.POINTER(Ramp))
        self.pending=bind(x,'XPending',I,P)
        self.next_event=bind(x,'XNextEvent',I,P,P)
        self.fd=bind(x,'XConnectionNumber',I,P)(self.d)
        self.output=current_output()
        self.crtc=self.channel()

    def channel(self):
        data=run(XR,'--current','--verbose')
        active=re.findall(r'^(\S+) connected (?:primary )?\d+x\d+[+-]\d+[+-]\d+',data,re.M)
        if active!=[self.output]:
            raise RuntimeError('请保持单个显示器连接。')
        idx=int(re.search(r'^\s*CRTC:\s+(\d+)',data.split(self.output+' connected',1)[1],re.M)[1])
        res=self.resources(self.d,self.root)
        if not res: raise RuntimeError('读取显示配置失败。')
        try:
            if idx>=res.contents.count: raise RuntimeError('显示通道已变化。')
            return res.contents.crtcs[idx]
        finally:self.free_res(res)

    def state(self):
        p=self.ramp(self.d,self.crtc)
        if not p: raise RuntimeError('无法读取显卡输出颜色表。')
        try:
            r=p.contents
            if not 2<=r.size<=65536: raise RuntimeError('显卡颜色表异常。')
            rows=[a[:r.size] for a in (r.r,r.g,r.b)]
            if all(max(a)==0 for a in rows): return 'black'
            if all(abs(n-round(65535*i/(r.size-1)))<=1 for a in rows for i,n in enumerate(a)):
                return 'normal'
            return 'custom'
        finally:self.release(p)

    def blackout(self):
        run(XR,'--output',self.output,'--brightness','0')
        if self.state()!='black': raise RuntimeError('黑屏未生效，请勿在本地显示敏感内容。')

    def hotkeys(self):
        # Only these two shortcuts are grabbed and only for the black interval.
        x,d=self.x,self.d
        supported=I()
        bind(x,'XkbSetDetectableAutoRepeat',I,P,I,C.POINTER(I))(d,1,C.byref(supported))
        if not supported.value: raise RuntimeError('键盘无法区分按住和连按，已取消黑屏。')
        code=bind(x,'XKeysymToKeycode',C.c_ubyte,P,L)
        self.home,self.backup=code(d,0xff50),code(d,ord('b'))
        if not self.home or not self.backup: raise RuntimeError('无法识别恢复按键。')
        grab=bind(x,'XGrabKey',I,P,I,C.c_uint,L,I,I,I)
        setter=bind(x,'XSetErrorHandler',P,P)
        errors=[]
        handler=C.CFUNCTYPE(I,P,P)(lambda d,e:errors.append(True) or 0)
        previous=setter(C.cast(handler,P))
        try:
            for locks in (0,2,16,18):
                grab(d,self.home,locks,self.root,0,1,1)
                grab(d,self.backup,locks|1|4|8,self.root,0,1,1)
            bind(x,'XSync',I,P,I)(d,0)
        finally:setter(previous)
        if errors: raise RuntimeError('Home 或备用组合键被占用，未开启黑屏。')
        bind(C.CDLL('libXrandr.so.2'),'XRRSelectInput',None,P,L,I)(d,self.root,7)

class DoubleHome:
    def __init__(self):
        self.down=False
        self.last=None
    def press(self,timestamp):
        if self.down: return False
        self.down=True
        previous=self.last
        self.last=timestamp
        return previous is not None and 35 <= (timestamp-previous)&0xffffffff <= 600
    def release(self):
        self.down=False

def cleanup():
    if not MARK.exists(): return
    # The normal desktop was verified to have unity gamma before setting black.
    original=MARK.read_text().strip()
    for _ in range(3):
        try:
            screen=Screen()
            if screen.output!=original: raise RuntimeError('输出已变化')
            if screen.state()=='black':
                run(XR,'--output',original,'--gamma','1:1:1','--brightness','1')
            if screen.state()!='black':
                MARK.unlink(missing_ok=True)
                return
        except Exception:
            # A second output may have appeared. Restore the original port only.
            try:
                data=run(XR,'--current')
                if re.search(r'^'+re.escape(original)+r' connected (?:primary )?\d+x\d+',data,re.M):
                    run(XR,'--output',original,'--gamma','1:1:1','--brightness','1')
                    MARK.unlink(missing_ok=True)
                    return
            except Exception: pass
        time.sleep(.25)
    save(ERROR,'恢复未确认。请接好原显示器，再按「恢复显示」。')
    raise RuntimeError(ERROR.read_text())

def service():
    stopped=False
    def stop(*_):
        nonlocal stopped
        stopped=True
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    ERROR.unlink(missing_ok=True)
    cleanup()
    screen=Screen()
    if screen.state()!='normal': raise RuntimeError('检测到自定义调色。请先关闭夜灯或恢复默认颜色。')
    screen.hotkeys()
    key=DoubleHome()
    ev=KeyEvent()
    period=int(os.environ.get('UU_PRIVACY_SECONDS','0'))
    start=time.monotonic()
    changed=start
    try:
        if stopped:return
        save(MARK,screen.output)
        screen.blackout()
        notify('READY=1\nSTATUS=Local display blanked')
        next_check=0
        while not stopped:
            now=time.monotonic()
            if period and now-start>=period:break
            while screen.pending(screen.d):
                screen.next_event(screen.d,C.byref(ev))
                if ev.type==2:
                    if ev.keycode==screen.backup and ev.state&13==13:return
                    if ev.keycode==screen.home and key.press(ev.time):return
                elif ev.type==3 and ev.keycode==screen.home:key.release()
                elif ev.type>=64:changed=now
            if now>=next_check:
                if changed is not None and now-changed>.12:
                    if screen.channel()!=screen.crtc:raise RuntimeError('显示输出已变化，防窥已停止。')
                    changed=None
                if screen.state()!='black':
                    if screen.channel()!=screen.crtc:raise RuntimeError('显示输出已变化，防窥已停止。')
                    screen.blackout()
                notify('WATCHDOG=1')
                next_check=now+.5
            if not screen.pending(screen.d):select.select([screen.fd],[],[],.15)
    finally: cleanup()

if __name__=='__main__':
    try:
        if sys.argv[1:] == ['--run']:service()
        elif sys.argv[1:] == ['--cleanup']:cleanup()
        elif sys.argv[1:] == ['--check']:print(Screen().state())
        else:raise SystemExit('Use the local display app.')
    except Exception as error:
        save(ERROR,str(error)[:140])
        raise
