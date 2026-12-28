#!/usr/bin/python3
import os,sys,subprocess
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
CSS=b"""
window {background:@theme_bg_color;}
headerbar {border:none;box-shadow:none;background-image:none;background-color:@theme_bg_color;}
#panel {border-radius:21px; background:alpha(@theme_base_color,0.72);border:1px solid alpha(@theme_fg_color,.065);}
#title {font-size:26px; font-weight:700; color:white;}
#caption {font-size:13px;color:#f2f7ff;}
#small {font-size:12px;font-weight:700;color:#f2faff;letter-spacing:1.6px;}
#action {border-radius:15px; color:#193870; background-image:none;background-color:rgba(255,255,255,.93);font-size:16px; font-weight:700;min-height:40px;padding:5px 12px;border:1px solid rgba(255,255,255,.85);box-shadow:0 4px 12px rgba(0,24,102,.15);text-shadow:none;transition:150ms ease-out;}
#action:hover {background-color:white;box-shadow:0 5px 16px rgba(0,28,100,.30);}
#action:active {background-color:#d5e3ff;box-shadow:0 1px 2px rgba(0,22,100,.20);}
#action:focus {outline:2px solid #ffffff;outline-offset:3px;}
#action:disabled {color:#314879;}
#key {padding:4px 9px; font-size:12px; font-weight:600;border-radius:8px;border:1px solid alpha(@theme_fg_color,.10);border-bottom-width:2px;background-color:alpha(@theme_fg_color,.055);}
#text {font-size:14px;font-weight:600;}
#soft {color:alpha(@theme_fg_color,.76);font-size:13px;}
#foot {color:alpha(@theme_fg_color,.75);font-size:12px;}
#mark {color:#649cff;}
#on {color:#34be92;}
#off {color:alpha(@theme_fg_color,.54);}
switch {min-width:44px; min-height:24px; border-radius:22px;}
switch:checked {background-color:#2485eb; border-color:#2485eb;}
switch slider {border-radius:50%;min-width:20px;min-height:20px;}
separator {background-color:alpha(@theme_fg_color,.09);}
"""
def label(t,key='text'):
    w=Gtk.Label(label=t,xalign=0)
    w.set_name(key)
    return w
def col(space=6,**opts):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=space,**opts)
def row(space=8,**opts):return Gtk.Box(spacing=space,**opts)
def sym(name):
    w=Gtk.Image.new_from_icon_name(name,Gtk.IconSize.LARGE_TOOLBAR)
    w.set_pixel_size(20)
    w.set_name('mark')
    return w

class Privacy(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='io.local.UUPrivacy',flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.win=None
        self.active=None
    def do_activate(self):
        if self.win:
            self.win.present()
            return
        provider=Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win=self.win=Gtk.ApplicationWindow(application=self,title='Veil · UU 黑屏防窥')
        win.set_icon_name('io.local.UUPrivacy')
        win.set_position(Gtk.WindowPosition.CENTER)
        win.set_resizable(False)
        header=Gtk.HeaderBar(show_close_button=True)
        header.set_decoration_layout(':minimize,close')
        logo=row(9)
        icon=Path(__file__).resolve().with_name('veil.svg')
        if not icon.exists():icon=icon.parent.parent/'assets/veil.svg'
        logo.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon),27,27,True)))
        logo.add(label('Veil   黑屏防窥'))
        header.pack_start(logo)
        win.set_titlebar(header)
        body=col(16,margin_left=20,margin_right=20,margin_bottom=18,margin_top=4)
        win.add(body)
        banner=Gtk.Overlay()
        banner.set_size_request(418,228)
        body.add(banner)
        self.scene=Scene()
        banner.add(self.scene)
        main=col(0,margin_left=24,margin_right=24,margin_top=24,margin_bottom=22)
        banner.add_overlay(main)
        main.add(label('VEIL    /    本地显示','small'))
        self.title=label('','title');self.title.set_margin_top(10)
        main.add(self.title)
        self.caption=label('','caption');self.caption.set_margin_top(3)
        main.add(self.caption)
        self.btn=Gtk.Button()
        self.btn.set_name('action')
        self.btn.connect('clicked',self.toggle)
        main.pack_end(self.btn,False,False,0)
        main.show_all()
        m=main.get_preferred_height().natural_height
        banner.set_size_request(max(418,main.get_preferred_width().natural_width),max(228,m+18))
        panel=col(0)
        panel.set_name('panel')
        body.add(panel)
        def item(icon):
            line=row(14,margin_top=15,margin_bottom=15,margin_left=19,margin_right=18)
            line.add(sym(icon));panel.add(line)
            return line
        def divider():
            panel.add(Gtk.Separator(margin_left=53,margin_right=18))
        auto=item('network-transmit-receive-symbolic')
        copy=col(5)
        copy.add(label('UU 连入时自动黑屏'))
        hint=row(5)
        self.bullet=label('●','off');hint.add(self.bullet)
        self.hint=label('','soft');hint.add(self.hint)
        copy.add(hint)
        auto.pack_start(copy,True,True,0)
        self.switch=Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.get_accessible().set_name('UU 远程桌面连入时自动黑屏')
        self.switch.set_active(ctl('is-enabled','--quiet',AUTO).returncode==0)
        self.switch.connect('state-set',self.switch_auto)
        auto.pack_end(self.switch,False,False,0)
        divider()
        home=item('input-keyboard-symbolic')
        home.pack_start(label('双击恢复'),True,True,0)
        home.add(label('Home','key'));home.add(label('Home','key'))
        home.set_tooltip_text('0.6 秒内按两次独立 Home 键')
        divider()
        keys=item('preferences-desktop-keyboard-shortcuts-symbolic')
        keys.pack_start(label('备用快捷键'),True,True,0)
        for k in ['Ctrl','Alt','Shift','B']:keys.add(label(k,'key'))
        footer=col(5,margin_left=5,margin_right=5)
        footer.add(label('关闭窗口或断开 UU 后仍保持黑屏。请保持显示器通电。','foot'))
        footer.add(label('在手机上重新打开 Veil，点「恢复显示」即可取消。','foot'))
        body.add(footer)
        STATE.mkdir(mode=0o700,exist_ok=True)
        self.files=Gio.File.new_for_path(str(STATE)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
        self.files.connect('changed',lambda *_:self.update())
        self.update()
        win.show_all()
        win.present()

    def error(self,reason):
        d=Gtk.MessageDialog(transient_for=self.win,modal=True,message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK,text='未能切换防窥状态')
        d.format_secondary_text(str(reason)[:180]);d.run();d.destroy()

    def switch_auto(self,w,enabled):
        try:
            if ctl('enable' if enabled else 'disable','--now',AUTO).returncode:
                raise RuntimeError('请检查自动检测服务。')
        except Exception as exc:
            self.error(exc);return True
        GLib.idle_add(self.update)
        return False

    def update(self):
        on=MARK.exists()
        try: status=STATUS.read_text().strip()
        except OSError:status=''
        hints={'waiting':'等待远程桌面连接','offline':'等待 UU 被控服务启动',
               'connected':'已连接 · 保持黑屏' if on else '本次连接已手动恢复',
               'error':'无法读取 UU 状态'}
        watching=self.switch.get_active()
        self.bullet.set_name('on' if watching and status in ('waiting','connected') else 'off')
        self.hint.set_text(hints.get(status,'请检查自动检测服务') if watching else '手动模式')
        if self.active!=on:
            self.active=on
            self.scene.set_state(on)
            self.btn.set_label('恢复显示' if on else '开启持续黑屏')
            self.btn.set_sensitive(False)
            GLib.timeout_add(420,self.enable)
        self.title.set_text('本地屏幕已隐藏' if on else '本地屏幕可见')
        self.caption.set_text('持续防窥，直到手动恢复' if on else '远程操作同步显示在本机')
        if ERROR.exists():
            self.title.set_text('请检查显示状态')
            self.caption.set_text('请尝试恢复或检查显示器连接')
        return False

    def enable(self):
        self.btn.set_sensitive(True)
        return False

    def toggle(self,button):
        if self.active!=MARK.exists():self.update();return
        button.set_sensitive(False)
        try:
            if self.active:restore()
            else:
                if ctl('start',UNIT).returncode or not MARK.exists():
                    raise RuntimeError(ERROR.read_text() if ERROR.exists() else '请确认使用 X11 桌面和单台显示器。')
        except Exception as exc:self.error(exc)
        self.update()
        GLib.timeout_add(420,self.enable)

if __name__=='__main__':sys.exit(Privacy().run(sys.argv))
