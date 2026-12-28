"""Drive the installed GTK window in a separate desktop session with fake services."""
import sys
import time
import tempfile
import traceback
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, sys.argv[1])
import app
from gi.repository import Gtk, GLib

calls = []
success = False


def control(command, *args):
    calls.append(command)
    if command == 'start':
        time.sleep(.08)
        app.MARK.touch()
    elif command == 'stop':
        app.MARK.unlink(missing_ok=True)
        app.ERROR.unlink(missing_ok=True)
    return SimpleNamespace(returncode=0)


def wait(milliseconds):
    loop = GLib.MainLoop()
    GLib.timeout_add(milliseconds, loop.quit)
    loop.run()


def exercise():
    global success
    try:
        assert ui.btn.get_sensitive() and not ui.active
        ui.btn.clicked()
        ui.btn.clicked()
        assert not ui.btn.get_sensitive()
        wait(800)
        assert ui.active and calls.count('start') == 1 and ui.btn.is_focus()
        assert not ui.scene.anim and ui.scene.alpha == 1
        ui.btn.clicked()
        wait(800)
        assert not ui.active and ui.btn.is_focus()
        ui.switch.set_active(False)
        wait(400)
        assert not ui.switch.get_state() and calls.count('disable') == 1
        ui.switch.set_active(True)
        wait(400)
        assert ui.switch.get_state() and calls.count('enable') == 1
        app.STATUS.write_text('connected')
        app.ERROR.write_text('unconfirmed')
        wait(250)
        assert ui.btn.get_label() == '尝试恢复显示'
        ui.btn.clicked()
        wait(300)
        assert not app.ERROR.exists() and calls.count('start') == 1
        Gtk.Settings.get_default().set_property('gtk-enable-animations', False)
        ui.scene.set_state(True)
        assert not ui.scene.anim and ui.scene.alpha == 1
        success = True
    except Exception:
        traceback.print_exc()
    finally:
        ui.quit()


with tempfile.TemporaryDirectory() as root:
    app.STATE = Path(root)
    app.MARK = app.STATE / 'active'
    app.ERROR = app.STATE / 'error'
    app.STATUS = app.STATE / 'watch'
    app.STATUS.write_text('waiting')
    app.ctl = control
    ui = app.Privacy()
    ui.set_application_id('io.local.VeilWindowTest')
    GLib.timeout_add(450, exercise)
    ui.run(['Veil'])
    sys.exit(0 if success else 1)
