// Native WPF controls, with non-activating Win32 display curtains.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Threading;
using Forms = System.Windows.Forms;
using System.Windows.Markup;

sealed class Curtain : Forms.Form {
    [DllImport("user32.dll")] static extern bool SetWindowDisplayAffinity(IntPtr h, uint a);
    [DllImport("user32.dll")] static extern bool GetWindowDisplayAffinity(IntPtr h, out uint a);
    [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr h, uint key, byte alpha, uint flags);
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override Forms.CreateParams CreateParams {
        get {
            var p=base.CreateParams;
            p.ExStyle |= 0x08000000 | 0x80000 | 0x20 | 0x80; // no activation, layered, pass-through, tool
            return p;
        }
    }
    public void Cover(Forms.Screen s) {
        StartPosition=Forms.FormStartPosition.Manual;
        BackColor=System.Drawing.Color.Black;
        ShowInTaskbar=false; FormBorderStyle=Forms.FormBorderStyle.None;
        Bounds=s.Bounds; TopMost=true;
        uint actual;
        if(!SetLayeredWindowAttributes(Handle,0,255,2) || !SetWindowDisplayAffinity(Handle,0x11) ||
           !GetWindowDisplayAffinity(Handle,out actual) || actual!=0x11)
            throw new InvalidOperationException("此桌面不支持排除捕获。请检查 Windows 版本与桌面合成。");
        Show(); Bounds=s.Bounds;
    }
}
sealed class Veil : Window {
    [DllImport("user32.dll")] static extern short GetAsyncKeyState(int key);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    readonly List<Curtain> covers=new List<Curtain>();
    readonly DispatcherTimer tick=new DispatcherTimer();
    readonly DispatcherTimer watch=new DispatcherTimer();
    readonly Dictionary<string,long> sizes=new Dictionary<string,long>();
    Border card;
    Button action;
    TextBlock title,sub;
    CheckBox auto;
    bool previous=false,enabled=false;
    long last=-1000;
    readonly System.Diagnostics.Stopwatch elapsed=System.Diagnostics.Stopwatch.StartNew();
    long stopAt=0, busyUntil=0;
    string directory;
    readonly string pref=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"UU-Veil","logs.txt");
    public Veil() {
        Title="Veil  ·  UU 黑屏防窥"; Width=460; SizeToContent=SizeToContent.Height;
        WindowStartupLocation=WindowStartupLocation.CenterScreen;
        ResizeMode=ResizeMode.CanMinimize;
        Background=new SolidColorBrush(Color.FromRgb(244,246,252));
        using(var stream=System.Reflection.Assembly.GetExecutingAssembly().GetManifestResourceStream("veil.ico")){
            if(stream!=null) Icon=System.Windows.Media.Imaging.BitmapFrame.Create(stream);
        }
        var layout=(StackPanel)XamlReader.Parse(@"
<StackPanel xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' Margin='22'>
 <StackPanel.Resources>
 <Style TargetType='Button'>
 <Setter Property='Cursor' Value='Hand'/>
 <Setter Property='Template'><Setter.Value><ControlTemplate TargetType='Button'>
 <Border Name='back' Background='{TemplateBinding Background}' CornerRadius='16' Padding='12,14'>
 <ContentPresenter HorizontalAlignment='Center' VerticalAlignment='Center'/></Border>
 <ControlTemplate.Triggers>
 <Trigger Property='IsMouseOver' Value='True'><Setter TargetName='back' Property='Opacity' Value='.88'/></Trigger>
 <Trigger Property='IsPressed' Value='True'><Setter TargetName='back' Property='Opacity' Value='.68'/></Trigger>
 </ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
 </Style></StackPanel.Resources>
 <Border Name='card' CornerRadius='24' Padding='24'>
 <Border.Background><LinearGradientBrush EndPoint='1,1'><GradientStop Color='#192465'/><GradientStop Color='#555AD6' Offset='.68'/><GradientStop Color='#4A9ED5' Offset='1'/></LinearGradientBrush></Border.Background>
 <StackPanel><TextBlock Foreground='#D9E6FF' FontSize='14' FontWeight='SemiBold' Text='VEIL    /    WINDOWS'/>
 <TextBlock Name='state' Foreground='White' FontSize='26' FontWeight='SemiBold' Margin='0,24,0,6'/>
 <TextBlock Name='detail' Foreground='#F0F5FF' Margin='0,0,0,22'/>
 <Button Name='toggle' Background='White' Foreground='#222C83' FontSize='16' FontWeight='SemiBold'/></StackPanel></Border>
 <Button Name='test' Content='试用 15 秒' Background='#E1E6FC' Foreground='#243573' Margin='0,14,0,0'/>
 <Border Background='White' CornerRadius='18' Padding='18' Margin='0,14,0,0'>
 <StackPanel><CheckBox Name='auto' Content='UU 被控日志触发（实验）' Foreground='#162047' FontSize='15'/>
 <TextBlock Text='仅在应用运行时监测选定目录，可能误判。' Margin='0,7,0,0' Foreground='#505B78'/></StackPanel></Border>
 <TextBlock Text='恢复显示    连按两次 Home 或按 Ctrl + Alt + Shift + B' Foreground='#263356' Margin='6,18,0,6'/>
 <TextBlock Text='先试用，确认远端可见。退出程序会恢复显示。' Foreground='#535E78' Margin='6,0,0,4'/>
</StackPanel>");
        Content=layout;
        card=(Border)layout.FindName("card");
        title=(TextBlock)layout.FindName("state"); sub=(TextBlock)layout.FindName("detail");
        action=(Button)layout.FindName("toggle");
        auto=(CheckBox)layout.FindName("auto");
        action.Click+=delegate { if(enabled) Restore(); else Start(false); };
        ((Button)layout.FindName("test")).Click+=delegate { if(!enabled) Start(true); };
        auto.Click+=delegate { Choose(); };
        tick.Interval=TimeSpan.FromMilliseconds(35);tick.Tick+=delegate{CheckKeys();};
        watch.Interval=TimeSpan.FromSeconds(1);watch.Tick+=delegate{Observe(false);};
        Closed+=delegate{Restore();watch.Stop();};
        Microsoft.Win32.SystemEvents.DisplaySettingsChanged+=delegate {
            Dispatcher.BeginInvoke(new Action(()=>{if(enabled)Restore();}));
        };
        try { if(File.Exists(pref)){directory=File.ReadAllText(pref);if(Directory.Exists(directory)){
            auto.IsChecked=true;Observe(true);if(auto.IsChecked==true)watch.Start();
        }}}catch(IOException){}
        PaintState();
    }
    void Choose() {
        try {
            if(auto.IsChecked!=true){watch.Stop();sizes.Clear(); File.Delete(pref); return;}
            using(var pick=new Forms.FolderBrowserDialog()){
                pick.Description="选择含 connection_log_controlled*.slog 的 UU 被控端目录";
                if(pick.ShowDialog()!=Forms.DialogResult.OK){auto.IsChecked=false;return;}
                directory=pick.SelectedPath;
                if(!Directory.EnumerateFiles(directory,"connection_log_controlled*.slog").Any())
                    throw new IOException("未找到对应的被控日志。请使用手动模式。");
            }
            Directory.CreateDirectory(Path.GetDirectoryName(pref));File.WriteAllText(pref,directory);
            sizes.Clear();Observe(true);if(auto.IsChecked==true)watch.Start();
        }catch(Exception ex){auto.IsChecked=false;MessageBox.Show(ex.Message);}
    }
    void Observe(bool initial) {
        try {
            long growth=0;
            foreach(var f in Directory.EnumerateFiles(directory,"connection_log_controlled*.slog")){
                long old; sizes.TryGetValue(f,out old);long n=new FileInfo(f).Length;
                growth+=Math.Max(0,n-old);sizes[f]=n;
            }
            if(initial||growth==0)return;
            long t=elapsed.ElapsedMilliseconds;
            bool fire=t>=busyUntil && growth>=8192;
            busyUntil=t+15000;
            if(fire&&!enabled)Start(false);
        }catch(Exception){auto.IsChecked=false;watch.Stop();}
    }
    void PaintState() {
        title.Text=enabled?"本地遮罩已开启":"本地画面正常显示";
        sub.Text=enabled?(stopAt>0?"试用中 · 15 秒后恢复":"持续防窥 · 可最小化窗口"):"保持显示器通电，手机可远程恢复";
        action.Content=enabled?"恢复显示":"开启持续黑屏";
        if(SystemParameters.ClientAreaAnimation)
            card.BeginAnimation(OpacityProperty,new DoubleAnimation(.62,1,TimeSpan.FromMilliseconds(230)));
    }
    void Start(bool trial) {
        if(enabled)return;
        try {
            foreach(var s in Forms.Screen.AllScreens){var f=new Curtain();covers.Add(f);f.Cover(s);}
            enabled=true; previous=false;last=-1000; stopAt=trial?elapsed.ElapsedMilliseconds+15000:0;
            tick.Start();PaintState();
        }catch(Exception ex){Restore();MessageBox.Show(ex.Message,"Veil");}
    }
    void Restore() {
        tick.Stop();foreach(var c in covers)c.Dispose();covers.Clear();enabled=false;PaintState();
    }
    bool Down(int k){return (GetAsyncKeyState(k)&0x8000)!=0;}
    void CheckKeys(){
        long t=elapsed.ElapsedMilliseconds;
        bool home=Down(0x24);
        bool twice=home&&!previous&&t-last<600;
        if(home&&!previous)last=t;
        previous=home;
        if(twice||(Down(17)&&Down(18)&&Down(16)&&Down(66))||(stopAt>0&&t>=stopAt))Restore();
    }
    [STAThread] public static void Main(string[] args) {
        try {SetProcessDpiAwarenessContext(new IntPtr(-4));}catch(EntryPointNotFoundException){}
        bool fresh;
        using(var mutex=new System.Threading.Mutex(true,"Local\\UUVeiLApp",out fresh)){
            if(!fresh)return;
            var app=new Application();var w=new Veil();
            if(Array.IndexOf(args,"--smoke")>=0){w.Show();w.Close();return;}
            app.Run(w);
        }
    }
}
