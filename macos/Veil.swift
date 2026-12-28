import AppKit
import SwiftUI
import CoreGraphics

struct Ramp {
    let display: CGDirectDisplayID
    let red, green, blue: [CGGammaValue]
    init?(_ display: CGDirectDisplayID) {
        self.display = display
        let size = CGDisplayGammaTableCapacity(display)
        guard size >= 2 && size <= 65536 else {return nil}
        var r = [CGGammaValue](repeating:0,count:Int(size)), g=r, b=r
        var n: UInt32 = 0
        guard CGGetDisplayTransferByTable(display,size,&r,&g,&b,&n) == .success, n > 1 else {return nil}
        red=Array(r.prefix(Int(n)));green=Array(g.prefix(Int(n)));blue=Array(b.prefix(Int(n)))
    }
    var dark: Bool { [red,green,blue].allSatisfy { ($0.max() ?? 1) < 0.001 } }
    func black() -> Bool {
        let z = [CGGammaValue](repeating:0,count:red.count)
        return CGSetDisplayTransferByTable(display,UInt32(z.count),z,z,z) == .success
    }
    func restore() -> Bool {
        CGSetDisplayTransferByTable(display,UInt32(red.count),red,green,blue) == .success
    }
}

final class StateModel: NSObject, ObservableObject {
    @Published var on=false
    @Published var watching=false
    @Published var detail="保持显示器通电，手机可远程恢复"
    private var saved=[Ramp]()
    private var keys: Timer?, monitor: Timer?
    private var wasDown=false
    private var lastHome:TimeInterval = -1
    private var deadline:TimeInterval = 0
    private var lastChange:TimeInterval = -100
    private var folder:URL?
    private var sizes=[String:Int]()
    private let prefs=UserDefaults.standard
    private var now: TimeInterval {ProcessInfo.processInfo.systemUptime}
    override init() {
        super.init()
        NotificationCenter.default.addObserver(self,selector:#selector(exitCurtain),name:NSApplication.willTerminateNotification,object:nil)
        NotificationCenter.default.addObserver(self,selector:#selector(changed),name:NSApplication.didChangeScreenParametersNotification,object:nil)
        NSWorkspace.shared.notificationCenter.addObserver(self,selector:#selector(exitCurtain),name:NSWorkspace.willSleepNotification,object:nil)
        if let path=prefs.string(forKey:"controlledLogs") { beginWatch(URL(fileURLWithPath:path)) }
    }
    func screens() -> [CGDirectDisplayID] {
        NSScreen.screens.compactMap { ($0.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber)?.uint32Value }
    }
    func start(_ trial:Bool) {
        guard !on else {return}
        let all=screens()
        saved=all.compactMap {Ramp($0)}
        guard !saved.isEmpty, saved.count == NSScreen.screens.count, !saved.contains(where:{$0.dark}) else {
            saved=[];detail="当前屏幕不支持读取颜色表";return
        }
        guard saved.allSatisfy({$0.black()}), saved.allSatisfy({Ramp($0.display)?.dark == true}) else {
            restore();detail="此屏幕无法验证黑屏，已尝试恢复";return
        }
        on=true;wasDown=false;lastHome = -1;deadline=trial ? now+15 : 0
        detail=trial ? "试用中 · 15 秒后恢复" : "持续防窥 · 可关闭窗口"
        keys=Timer.scheduledTimer(withTimeInterval:0.04,repeats:true){[weak self] _ in self?.pollKeys()}
    }
    @objc func changed() {
        if on && Set(screens()) != Set(saved.map{$0.display}) {restore()}
    }
    @objc func exitCurtain() {if on {restore()}}
    func restore() {
        keys?.invalidate();keys=nil
        let ok=saved.map{$0.restore()}.allSatisfy{$0}
        if !ok || saved.contains(where:{Ramp($0.display)?.dark == true}) {CGDisplayRestoreColorSyncSettings()}
        saved=[];on=false;detail="已恢复本地显示"
    }
    func pollKeys() {
        let home=CGEventSource.keyState(.combinedSessionState,key:115)
        let twice=home && !wasDown && now-lastHome<0.6
        if home && !wasDown {lastHome=now}
        wasDown=home
        let shortcut=CGEventSource.flagsState(.combinedSessionState).isSuperset(of:[.maskAlternate,.maskControl,.maskShift]) && CGEventSource.keyState(.combinedSessionState,key:11)
        if twice || shortcut || (deadline>0 && now>=deadline) {restore()}
    }
    func toggleWatch(_ active:Bool) {
        monitor?.invalidate();monitor=nil;watching=false
        prefs.removeObject(forKey:"controlledLogs")
        if !active {return}
        let panel=NSOpenPanel()
        panel.canChooseDirectories=true;panel.canChooseFiles=false;panel.allowsMultipleSelection=false
        panel.message="选择包含 connection_log_controlled*.slog 的 UU 被控日志目录"
        if panel.runModal() == .OK,let url=panel.url {beginWatch(url)}
    }
    func beginWatch(_ url:URL) {
        folder=url;sizes=[:]
        guard scan(true) else {detail="未找到适用的被控日志，请手动开启";return}
        watching=true;prefs.set(url.path,forKey:"controlledLogs")
        monitor=Timer.scheduledTimer(withTimeInterval:1,repeats:true){[weak self] _ in
            if self?.scan(false) == false {self?.toggleWatch(false);self?.detail="无法读取日志目录，自动检测已停用"}
        }
    }
    func scan(_ initial:Bool) -> Bool {
        guard let url=folder,let entries=try? FileManager.default.contentsOfDirectory(at:url,includingPropertiesForKeys:[.fileSizeKey]) else {return false}
        var growth=0
        for entry in entries where entry.lastPathComponent.hasPrefix("connection_log_controlled") && entry.pathExtension == "slog" {
            guard let n=try? entry.resourceValues(forKeys:[.fileSizeKey]).fileSize else {continue}
            growth += max(0,n-(sizes[entry.path] ?? 0));sizes[entry.path]=n
        }
        if !initial && growth>0 {
            let trigger=growth>=8192 && now-lastChange>=15
            lastChange=now
            if trigger && !on {start(false)}
        }
        return !sizes.isEmpty
    }
}
struct Panel: View {
    @ObservedObject var model:StateModel
    @Environment(\.accessibilityReduceMotion) var reduce
    private let visible = NSImage(named:"visible")
    private let hidden = NSImage(named:"private")

    var body: some View {
        VStack(spacing:0) {
            ZStack {
                if let image = visible {
                    Image(nsImage:image).resizable()
                }
                if let image = hidden {
                    Image(nsImage:image).resizable().opacity(model.on ? 1 : 0)
                        .animation(reduce ? nil : .easeOut(duration:0.3),value:model.on)
                }
            }
            .frame(width:280,height:176)
            .accessibilityHidden(true)
            Text(model.on ? "本地屏幕已变黑" : "本地屏幕可见")
                .font(.system(size:25,weight:.semibold)).padding(.top,12)
            Text(model.detail).font(.body).foregroundColor(.secondary)
                .multilineTextAlignment(.center).padding(.top,6)
            Button {
                if model.on { model.restore() } else { model.start(false) }
            } label: {
                Text(model.on ? "恢复显示" : "开启持续黑屏")
                    .font(.headline).frame(maxWidth:.infinity).padding(.vertical,6)
            }
            .buttonStyle(.borderedProminent).controlSize(.large).padding(.top,20)
            Button("试用 15 秒") { model.start(true) }
                .disabled(model.on).controlSize(.large).padding(.vertical,12)
            Divider()
            VStack(alignment:.leading,spacing:6) {
                Toggle("根据 UU 日志自动黑屏（实验）",
                       isOn:Binding(get:{model.watching},set:{model.toggleWatch($0)}))
                    .toggleStyle(.switch).font(.headline)
                Text("仅检查指定目录的文件大小，可能误判。")
                    .foregroundColor(.secondary)
            }
            .frame(maxWidth:.infinity,alignment:.leading).padding(.vertical,16)
            Divider()
            VStack(alignment:.leading,spacing:6) {
                Text("连按两次 Home 恢复显示，或按 ⌃ ⌥ ⇧ B")
                Text("请先试用并确认手机画面正常。退出时会恢复显示。")
                    .foregroundColor(.secondary)
            }.frame(maxWidth:.infinity,alignment:.leading).padding(.top,16)
        }.padding(.horizontal,30).padding(.vertical,22).frame(width:428)
    }
}
final class Delegate:NSObject,NSApplicationDelegate {
    var win:NSWindow!
    let model=StateModel()
    func applicationDidFinishLaunching(_ notification:Notification) {
        let main=NSMenu(), item=NSMenuItem(), menu=NSMenu()
        main.addItem(item);item.submenu=menu
        menu.addItem(withTitle:"退出 Veil",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        NSApp.mainMenu=main
        if CommandLine.arguments.contains("--smoke") {
            precondition(NSImage(named:"visible") != nil && NSImage(named:"private") != nil)
        }
        win=NSWindow(contentViewController:NSHostingController(rootView:Panel(model:model)))
        win.title="Veil · UU 黑屏防窥";win.styleMask=[.titled,.closable,.miniaturizable];win.isReleasedWhenClosed=false
        win.center();win.makeKeyAndOrderFront(nil);NSApp.activate(ignoringOtherApps:true)
        if CommandLine.arguments.contains("--smoke") {DispatchQueue.main.asyncAfter(deadline:.now()+0.4){NSApp.terminate(nil)}}
    }
    func applicationShouldHandleReopen(_ sender:NSApplication,hasVisibleWindows flag:Bool)->Bool {
        win.makeKeyAndOrderFront(nil);return true
    }
}
let app=NSApplication.shared
let delegate=Delegate()
app.setActivationPolicy(.regular)
app.delegate=delegate
app.run()
