using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using Helix.Desktop.Services;
using Helix.Desktop.Views;

internal static class Program
{
    private static void Check(bool condition, string name)
    {
        if (!condition) throw new InvalidOperationException(name);
        Console.WriteLine("OK: " + name);
    }

    [STAThread]
    private static void Main()
    {
        // Unique test mutex: an already open Helix is never affected.
        string mutex = @"Local\Helix.SmokeTests." + Guid.NewGuid().ToString("N");
        using (var first = new SingleInstance(mutex))
        {
            using var duplicate = new SingleInstance(mutex);
            Check(first.IsOwner && !duplicate.IsOwner, "segunda instância não adquire a sessão");
        }
        using (var restart = new SingleInstance(mutex))
            Check(restart.IsOwner, "sessão liberada permite reabrir o aplicativo");

        var app = new Helix.Desktop.App();
        app.InitializeComponent();
        app.ShutdownMode = ShutdownMode.OnExplicitShutdown;
        var main = new MainWindow();
        Check(main.Icon != null && main.Icon.Width > 0, "logo da web carregada como ícone do desktop");
        Check(main.WindowStyle == WindowStyle.SingleBorderWindow, "janela principal usa moldura nativa");
        Check(main.WindowState == WindowState.Normal, "abertura sem tela cheia forçada");
        Check(main.ShowInTaskbar && main.ResizeMode == ResizeMode.CanResize, "redimensionamento e barra de tarefas habilitados");
        var hwnd = new WindowInteropHelper(main).EnsureHandle();
        const int nativeControls = 0x00C00000 | 0x00080000 | 0x00040000 | 0x00020000 | 0x00010000;
        int style = GetWindowLong(hwnd, -16);
        Check((style & nativeControls) == nativeControls, "Windows gerencia título, menu, bordas e botões de janela");
        Check(main.FindName("SettingsHost") is ContentControl, "configurações permanecem dentro da janela principal");
        Check(main.FindName("MaximizeButton") == null, "nenhum botão duplicado de maximização");
        using (var panel = new SettingsPanel())
        {
            Check(panel.FindName("SettingsForm") is TabControl tabs && tabs.Items.Count == 6,
                "painel reúne seis abas sem diagnóstico de rede");
            Check(panel.FindName("VoiceMutedInput") is CheckBox && panel.FindName("MutedInput") is CheckBox,
                "mute de áudio e pausa de respostas têm controles separados");
            Check(panel.FindName("LogsGrid") is DataGrid && panel.FindName("ProfileInput") is ComboBox,
                "logs e seleção de perfil disponíveis no painel");
        }
        main.Close();
        var splash = new SplashWindow();
        Check(splash.WindowStyle == WindowStyle.SingleBorderWindow && splash.ResizeMode == ResizeMode.CanMinimize,
            "tela de abertura permite minimizar e fechar pelo Windows");
        splash.Close();
        app.Shutdown();
    }

    [DllImport("user32.dll", EntryPoint = "GetWindowLongW")]
    private static extern int GetWindowLong(IntPtr window, int index);
}
