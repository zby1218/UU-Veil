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
    Image hidden;
    Button trialButton;
    static SolidColorBrush BrushesForTheme(byte red, byte green, byte blue) {
        return new SolidColorBrush(Color.FromRgb(red,green,blue));
    }
    static System.Windows.Media.Imaging.BitmapImage Picture(string name) {
        using(var stream=typeof(Veil).Assembly.GetManifestResourceStream(name)){
            var image=new System.Windows.Media.Imaging.BitmapImage();
            image.BeginInit();
            image.CacheOption=System.Windows.Media.Imaging.BitmapCacheOption.OnLoad;
            image.StreamSource=stream;
            image.EndInit();
            image.Freeze();
            return image;
        }
    }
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
        bool dark = false;
        try {
            dark = (int)Microsoft.Win32.Registry.GetValue(
                @"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                "AppsUseLightTheme", 1) == 0;
        } catch (Exception) { /* Keep the light palette if the setting is unavailable. */ }
        Background = dark ? BrushesForTheme(32,33,36) : BrushesForTheme(249,250,251);
        Foreground = dark ? Brushes.White : BrushesForTheme(24,29,39);
        if(SystemParameters.HighContrast) {
            Background = SystemColors.WindowBrush;
            Foreground = SystemColors.WindowTextBrush;
        }
        using(var stream=System.Reflection.Assembly.GetExecutingAssembly().GetManifestResourceStream("veil.ico")){
            if(stream!=null) Icon=System.Windows.Media.Imaging.BitmapFrame.Create(stream);
        }
        var layout=(StackPanel)XamlReader.Parse(@"
<StackPanel xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' Margin='30,22,30,24'>
 <StackPanel.Resources>
 <Style TargetType='Button'>
 <Setter Property='Cursor' Value='Hand'/>
 <Setter Property='Template'><Setter.Value><ControlTemplate TargetType='Button'>
 <Border Name='back' Background='{TemplateBinding Background}' CornerRadius='13' Padding='12,13' BorderThickness='2' BorderBrush='Transparent'>
 <ContentPresenter HorizontalAlignment='Center' VerticalAlignment='Center'/></Border>
 <ControlTemplate.Triggers>
 <Trigger Property='IsMouseOver' Value='True'><Setter TargetName='back' Property='Opacity' Value='.93'/></Trigger>
 <Trigger Property='IsPressed' Value='True'><Setter TargetName='back' Property='Opacity' Value='.8'/></Trigger>
 <Trigger Property='IsKeyboardFocused' Value='True'><Setter TargetName='back' Property='BorderBrush' Value='#79BFFF'/></Trigger>
 <Trigger Property='IsEnabled' Value='False'><Setter TargetName='back' Property='Opacity' Value='.50'/></Trigger>
 </ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
 </Style></StackPanel.Resources>
 <Grid Width='280' Height='176'>
  <Image Name='visible' AutomationProperties.Name='本地显示器与远程手机示意'/>
  <Image Name='hidden' Opacity='0'/>
 </Grid>
 <TextBlock Name='state' FontSize='25' FontWeight='SemiBold' TextAlignment='Center' Margin='0,14,0,6'/>
 <TextBlock Name='detail' TextAlignment='Center' TextWrapping='Wrap' FontSize='14' Opacity='.85' Margin='0,0,0,20'/>
 <Button Name='toggle' Background='#0563CD' Foreground='White' FontSize='16' FontWeight='SemiBold'/>
 <Button Name='test' Content='试用 15 秒' Background='Transparent' FontSize='14' Margin='0,4,0,6'/>
 <Border BorderThickness='0,1,0,1' Padding='0,16' Name='rules'>
  <StackPanel><CheckBox Name='auto' Content='根据 UU 日志自动黑屏（实验）' FontSize='15'/>
   <TextBlock Text='仅检查指定目录的文件大小，可能误判。' Margin='20,6,0,0' FontSize='13' Opacity='.84' TextWrapping='Wrap'/>
  </StackPanel>
 </Border>
 <TextBlock Text='连按两次 Home 恢复显示，或按 Ctrl + Alt + Shift + B' TextWrapping='Wrap' FontSize='13' Margin='0,16,0,4'/>
 <TextBlock Text='请先试用并确认手机画面正常。退出时会恢复显示。' TextWrapping='Wrap' FontSize='13' Opacity='.84'/>
</StackPanel>");
        Content=layout;
        ((Border)layout.FindName("rules")).BorderBrush=dark ? Brushes.DimGray : Brushes.LightGray;
        hidden=(Image)layout.FindName("hidden");
        hidden.Source=Picture("private.png");
        ((Image)layout.FindName("visible")).Source=Picture("visible.png");
        trialButton=(Button)layout.FindName("test");
        trialButton.Foreground=Foreground;
        title=(TextBlock)layout.FindName("state"); sub=(TextBlock)layout.FindName("detail");
        action=(Button)layout.FindName("toggle");
        auto=(CheckBox)layout.FindName("auto");
        auto.Foreground=Foreground;
        if(SystemParameters.HighContrast) {
            action.Foreground=SystemColors.HighlightTextBrush;
            action.Background=SystemColors.HighlightBrush;
        }
        action.Click+=delegate { if(enabled) Restore(); else Start(false); };
        trialButton.Click+=delegate { if(!enabled) Start(true); };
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
        title.Text=enabled?"本地遮罩已开启":"本地屏幕可见";
        sub.Text=enabled?(stopAt>0?"试用中 · 15 秒后恢复":"持续防窥 · 可最小化窗口"):"请保持显示器通电，手机可远程恢复";
        action.Content=enabled?"恢复显示":"开启持续黑屏";
        trialButton.IsEnabled=!enabled;
        double target=enabled?1:0;
        if(SystemParameters.ClientAreaAnimation) {
            var change=new DoubleAnimation(target,TimeSpan.FromMilliseconds(300));
            change.EasingFunction=new CubicEase{EasingMode=EasingMode.EaseOut};
            hidden.BeginAnimation(OpacityProperty,change);
        } else {
            hidden.BeginAnimation(OpacityProperty,null);
            hidden.Opacity=target;
        }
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
