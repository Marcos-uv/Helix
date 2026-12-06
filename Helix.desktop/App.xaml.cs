using System.Windows;
using Helix.Desktop.Views;
using Helix.Desktop.Services;

namespace Helix.Desktop;

public partial class App : Application
{
    private SingleInstance? _instance;
    private readonly CancellationTokenSource _startupCancellation = new();
    private bool _startupCompleted;

    protected override async void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        _instance = new SingleInstance();
        if (!_instance.IsOwner)
        {
            SingleInstance.ActivateExisting();
            Shutdown();
            return;
        }

        ShutdownMode = ShutdownMode.OnExplicitShutdown;
        var splash = new SplashWindow();
        var mainWindow = new MainWindow();
        var cancellation = _startupCancellation.Token;
        splash.Closed += (_, _) =>
        {
            if (!_startupCompleted) _startupCancellation.Cancel();
        };
        try
        {
            splash.Show();
            splash.UpdateProgress(13);
            var initialization = mainWindow.InitializeAsync().WaitAsync(cancellation);
            var progress = 13d;

            while (!initialization.IsCompleted)
            {
                await Task.WhenAny(initialization, Task.Delay(16, cancellation));
                cancellation.ThrowIfCancellationRequested();
                if (!initialization.IsCompleted)
                {
                    progress = Math.Min(92, progress + Math.Max(0.03, (92 - progress) * 0.005));
                    splash.UpdateProgress(progress);
                }
            }

            await initialization;
            var completionStart = progress;
            const int completionFrames = 18;
            for (var frame = 1; frame <= completionFrames; frame++)
            {
                cancellation.ThrowIfCancellationRequested();
                var position = frame / (double)completionFrames;
                var easedPosition = 1 - Math.Pow(1 - position, 3);
                splash.UpdateProgress(completionStart + ((100 - completionStart) * easedPosition));
                await Task.Delay(16, cancellation);
            }
            await Task.Delay(80, cancellation);

            MainWindow = mainWindow;
            if (splash.WindowState == WindowState.Minimized)
            {
                mainWindow.WindowState = WindowState.Minimized;
                mainWindow.ShowActivated = false;
            }
            _startupCompleted = true;
            ShutdownMode = ShutdownMode.OnMainWindowClose;
            mainWindow.Show();
            splash.Close();
        }
        catch (OperationCanceledException)
        {
            mainWindow.Close();
            Shutdown();
        }
        catch (Exception)
        {
            mainWindow.Close();
            splash.Close();
            MessageBox.Show("Não foi possível abrir a Helix. Confira se o backend está disponível e tente novamente.",
                "Helix", MessageBoxButton.OK, MessageBoxImage.Error);
            Shutdown(1);
        }
    }

    protected override void OnExit(ExitEventArgs e)
    {
        _startupCancellation.Cancel();
        _instance?.Dispose();
        _startupCancellation.Dispose();
        base.OnExit(e);
    }
}
