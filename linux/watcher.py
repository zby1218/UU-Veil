"""Detect an inbound UU desktop on this Linux/X11 host. Never ends the blackout."""
import os
import subprocess
import time
from pathlib import Path

from engine import MARK, STATE, UNIT, notify, save

AUTO = 'uu-display-watch.service'
STATUS = STATE / 'watch'
LATCH = STATE / 'handled'
PROC = Path('/proc')

def server_pids():
    found=set()
    for entry in os.scandir(PROC):
        if not entry.name.isdigit():continue
        try:
            path=PROC/entry.name
            if (path/'comm').read_bytes().strip()==b'uuyc_server' and path.stat().st_uid==0:
                found.add(int(entry.name))
        except OSError:continue
    return found

def sample(pid):
    # The sender is stable while capture/encoder workers can be recreated.
    base=PROC/str(pid)
    try:
        if (base/'comm').read_bytes().strip()!=b'uuyc_server':return set(),False
        with os.scandir(base/'task') as tasks:
            senders=set()
            capture=False
            for task in tasks:
                try:
                    with open(task.path+'/comm','rb') as f: name=f.read().strip()
                except FileNotFoundError:continue
                if name==b'rtp_send_contro':senders.add(f'{pid}-{task.name}')
                if name==b'XShmCapture':capture=True
            return senders,capture
    except (FileNotFoundError,ProcessLookupError):
        return set(),False

class Sessions:
    """A handled sender stays handled after any manual restore or daemon restart."""
    def __init__(self, path=LATCH):
        self.path=path
        self.handled=set(path.read_text().split()) if path.exists() else set()
        self.absent_since=None

    def observe(self,senders,desktops,now):
        previous=self.handled.copy()
        fire=False
        if not senders:
            if self.absent_since is None:self.absent_since=now
            if now-self.absent_since>=1.0:self.handled.clear()
        else:
            self.absent_since=None
            if desktops:
                fire=bool(desktops-self.handled)
                self.handled=desktops|(self.handled&senders)
        if previous!=self.handled:save(self.path,' '.join(sorted(self.handled)))
        return fire

def child_env():
    # Only the supervisor should send heartbeat/readiness messages to systemd.
    return {k:v for k,v in os.environ.items() if k not in
            ('NOTIFY_SOCKET','WATCHDOG_USEC','WATCHDOG_PID')}

def activate():
    if MARK.exists():return 'already'
    result=subprocess.run(['/usr/bin/systemctl','--user','start',UNIT],
                          capture_output=True,timeout=17,env=child_env())
    return 'started' if result.returncode==0 else 'failed'

def watch():
    pids=set()
    next_search=0
    prev=None
    sessions=Sessions()
    ready=False
    last_beat=0
    while True:
        now=time.monotonic()
        # Use only the server's kernel thread names. No session, keyboard or screen data.
        if now>=next_search:
            pids=server_pids()
            next_search=now+(8 if pids else 1)
        try:
            senders=set()
            desktops=set()
            for pid in pids:
                ids,capture=sample(pid)
                senders.update(ids)
                if capture:desktops.update(ids)
            if sessions.observe(senders,desktops,now):
                # Consume the connection even when the service is already running.
                # Never restart a service or undo a manual restore during this session.
                result=activate()
                print('Desktop connected:',result,flush=True)
                if result=='failed':
                    subprocess.run(['/usr/bin/notify-send','-u','critical','UU 黑屏防窥',
                                    '自动黑屏失败，请检查显示器和防窥软件。'],timeout=3,check=False,env=child_env())
            status='connected' if sessions.handled else ('waiting' if pids else 'offline')
            if not senders and pids and not all((PROC/str(p)).exists() for p in pids):next_search=0
        except (PermissionError,OSError,subprocess.TimeoutExpired):
            status='error'
            next_search=0
        if prev!=status:
            if prev=='connected' and status in ('waiting','offline'):
                print('Desktop disconnected. Display state unchanged.',flush=True)
            save(STATUS,status)
            prev=status
        if not ready:
            notify('READY=1')
            ready=True
        if now-last_beat>=4:
            notify('WATCHDOG=1')
            last_beat=now
        time.sleep(.15 if pids else .5)

if __name__=='__main__':watch()
