#!/usr/bin/python3
import os,sys,subprocess
from threading import Thread
from pathlib import Path
from engine import UNIT,MARK,ERROR,STATE,cleanup
from watcher import AUTO,STATUS

def ctl(*args):
    return subprocess.run(['/usr/bin/systemctl','--user',*args],capture_output=True,text=True,timeout=25)

def restore():
    if ctl('stop',UNIT).returncode:raise RuntimeError('无法停止黑屏，请按两次 Home。')
    if MARK.exists():cleanup()
    ERROR.unlink(missing_ok=True)

if __name__=='__main__' and sys.argv[1:]==['--restore']:
    restore()
    sys.exit()

import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,Gio,GLib,GdkPixbuf
from scene import Scene

GLib.set_prgname('io.local.UUPrivacy')
GLib.set_application_name('Veil · UU 黑屏防窥')
CSS = b"""
window,headerbar {background:@theme_bg_color;}
headerbar {border:none;box-shadow:none;}
#brand {font-size:1.04em;font-weight:600;}
#title {font-size:1.72em;font-weight:700;}
#caption {font-size:.98em;color:mix(@theme_bg_color,@theme_fg_color,.81);}
#hint {font-size:.91em;color:mix(@theme_bg_color,@theme_fg_color,.79);}
#key {border-radius:6px;border:1px solid alpha(@theme_fg_color,.22);border-bottom-width:2px;
      background:alpha(@theme_fg_color,.045);padding:3px 9px;font-size:.91em;font-weight:600;}
#action {border:none;box-shadow:none;background:#0563cd;color:white;border-radius:14px;
         font-weight:600;font-size:1.11em;min-height:46px;padding:2px 10px;text-shadow:none;}
#action:hover {background:#0057b9;}
#action:active {background:#064797;}
#action:focus {outline:2px solid @theme_fg_color;outline-offset:3px;}
#action:disabled {background:#486689;color:white;}
#help {border-radius:50%;min-height:32px;min-width:32px;padding:3px;}
switch {min-width:46px;min-height:25px;border-radius:22px;}
switch:checked {background:#0866cf;border-color:#0866cf;}
switch slider {min-width:21px;min-height:21px;border-radius:50%;}
separator {background:alpha(@theme_fg_color,.14);}
"""


def label(text, name='text', **kwargs):
    widget = Gtk.Label(label=text, **kwargs)
    widget.set_name(name)
    return widget


def box(gap=0, vertical=False, **kwargs):
    axis = Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL
    return Gtk.Box(orientation=axis, spacing=gap, **kwargs)


def help_button():
    button = Gtk.MenuButton()
    button.set_name('help')
    button.set_relief(Gtk.ReliefStyle.NONE)
    button.set_image(Gtk.Image.new_from_icon_name('help-about-symbolic', Gtk.IconSize.BUTTON))
    button.get_accessible().set_name('恢复显示的方法')
    button.set_tooltip_text('恢复显示的方法')
    pop = Gtk.Popover.new(button)
    info = box(9, True, margin=18)
    for text, style in [('如何恢复显示', 'brand'),
                        ('在电脑前，快速连按两次 Home。', 'text'),
                        ('备用按键为 Ctrl + Alt + Shift + B。', 'text'),
                        ('在手机上，打开 Veil 点「恢复显示」。', 'text'),
                        ('请保持显示器通电。黑屏期间本地键鼠仍可用。', 'hint')]:
        info.add(label(text, style, xalign=0))
    pop.add(info)
    info.show_all()
    button.set_popover(pop)
    return button


class Privacy(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='io.local.UUPrivacy', flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.win = None
        self.busy = None
        self.active = None

    def do_activate(self):
        if self.win:
            self.win.present()
            return
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                   Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = self.win = Gtk.ApplicationWindow(application=self, title='Veil · UU 黑屏防窥')
        win.set_icon_name('io.local.UUPrivacy')
        win.set_position(Gtk.WindowPosition.CENTER)
        win.set_resizable(False)
        win.connect('delete-event', lambda *_: self.busy is not None)
        header = Gtk.HeaderBar(show_close_button=True)
        header.set_decoration_layout(':minimize,close')
        brand = box(8, margin_left=6)
        icon = Path(__file__).resolve().with_name('veil.svg')
        if not icon.exists():
            icon = icon.parent.parent / 'assets/veil.svg'
        brand.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon), 25, 25, True)))
        brand.add(label('Veil 黑屏防窥', 'brand'))
        header.pack_start(brand)
        self.help = help_button()
        header.pack_end(self.help)
        win.set_titlebar(header)
        body = box(vertical=True, margin_left=32, margin_right=32, margin_top=9, margin_bottom=22)
        body.set_size_request(350, -1)
        win.add(body)
        self.scene = Scene()
        body.add(self.scene)
        self.title = label('', 'title', margin_top=13)
        body.add(self.title)
        self.caption = label('', 'caption', margin_top=6)
        body.add(self.caption)
        self.btn = Gtk.Button(margin_top=22, margin_bottom=25)
        self.btn.set_name('action')
        self.btn.connect('clicked', self.toggle)
        body.add(self.btn)
        body.add(Gtk.Separator())
        auto = box(18, margin_top=18, margin_bottom=18)
        details = box(5, True)
        details.add(label('UU 连入时自动黑屏', xalign=0))
        self.hint = label('', 'hint', xalign=0)
        details.add(self.hint)
        auto.pack_start(details, True, True, 0)
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.get_accessible().set_name('UU 远程桌面连入时自动黑屏')
        self.switch.set_active(ctl('is-enabled', '--quiet', AUTO).returncode == 0)
        self.switch.connect('state-set', self.switch_auto)
        auto.add(self.switch)
        body.add(auto)
        body.add(Gtk.Separator())
        keys = box(7, margin_top=17)
        keys.add(Gtk.Image.new_from_icon_name('input-keyboard-symbolic', Gtk.IconSize.MENU))
        keys.pack_start(label('恢复显示', xalign=0), True, True, 0)
        keys.add(label('连按两次', 'hint'))
        keys.add(label('Home', 'key'))
        body.add(keys)
        STATE.mkdir(mode=0o700, exist_ok=True)
        self.files = Gio.File.new_for_path(str(STATE)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.files.connect('changed', lambda *_: self.update())
        self.update()
        win.show_all()
        self.btn.grab_focus()
        win.present()

    def change(self, action, operation):
        if self.busy:
            return
        self.busy = action
        self.update()

        def finish(error):
            if action == 'watch':
                self.switch.set_state(self.wanted if not error else not self.wanted)
            self.busy = None
            self.update()
            if error:
                dialog = Gtk.MessageDialog(transient_for=self.win, modal=True,
                                           message_type=Gtk.MessageType.WARNING,
                                           buttons=Gtk.ButtonsType.OK, text='未能完成操作')
                dialog.format_secondary_text(str(error)[:180])
                dialog.run()
                dialog.destroy()
            (self.switch if action == 'watch' else self.btn).grab_focus()
            return False

        def worker():
            try:
                operation()
            except Exception as exc:
                GLib.idle_add(finish, exc)
            else:
                GLib.idle_add(finish, None)

        Thread(target=worker, daemon=True).start()

    def switch_auto(self, widget, enabled):
        if self.busy or widget.get_state() == enabled:
            return True
        self.wanted = enabled

        def apply():
            if ctl('enable' if enabled else 'disable', '--now', AUTO).returncode:
                raise RuntimeError('无法更改自动检测，请检查 UU 检测服务。')

        self.change('watch', apply)
        return True

    def update(self):
        on = MARK.exists()
        failed = ERROR.exists()
        try:
            status = STATUS.read_text().strip()
        except OSError:
            status = ''
        hints = {'waiting': '等待远程连接',
                 'offline': '等待 UU 被控服务启动',
                 'connected': '已连接，断开后保持黑屏' if on else '已连接，本次不会再自动黑屏',
                 'error': '无法读取 UU 状态，请手动开启'}
        hint = hints.get(status, '检测服务未就绪')
        if status == 'connected' and failed:
            hint = '已连接，请检查本地显示状态'
        if not self.switch.get_active():
            hint = '已关闭，可手动开启黑屏'
        if self.busy == 'watch':
            hint = '正在更改自动检测设置…'
        self.hint.set_text(hint)
        self.switch.get_accessible().set_description(hint)
        self.btn.set_sensitive(self.busy is None)
        self.switch.set_sensitive(self.busy is None)
        if self.busy in ('hide', 'show'):
            self.btn.set_label('正在开启…' if self.busy == 'hide' else '正在恢复…')
            return
        self.active = on
        self.scene.set_state(on and not failed)
        self.scene.set_opacity(0.45 if failed else 1.0)
        self.title.set_text('本地屏幕已变黑' if on else '本地屏幕可见')
        self.caption.set_text('关闭窗口或断开 UU 后仍保持黑屏' if on else '请保持显示器通电，手机可远程恢复')
        self.btn.set_label('恢复显示' if on else '开启持续黑屏')
        if failed:
            self.title.set_text('请检查本地屏幕')
            self.caption.set_text('显示状态未确认，请先恢复显示')
            self.btn.set_label('尝试恢复显示')
        self.btn.get_accessible().set_description(self.caption.get_text())

    def toggle(self, button):
        if self.busy or self.active != MARK.exists():
            self.update()
            return

        def hide():
            if ctl('start', UNIT).returncode or not MARK.exists():
                raise RuntimeError(ERROR.read_text() if ERROR.exists() else '请确认使用 X11 桌面和单台显示器。')

        if self.active or ERROR.exists():
            self.change('show', restore)
        else:
            self.change('hide', hide)


if __name__ == '__main__':
    sys.exit(Privacy().run(sys.argv))
