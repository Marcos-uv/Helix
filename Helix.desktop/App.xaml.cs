using System.Windows;
using Helix.Desktop.Views;

namespace Helix.Desktop;

public partial class App : Application
{
    protected override async void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);

        var splash = new SplashWindow();
        splash.Show();
        splash.UpdateProgress(13);

        var mainWindow = new MainWindow();
        var initialization = mainWindow.InitializeAsync();
        var progress = 13d;

        while (!initialization.IsCompleted)
        {
            await Task.WhenAny(initialization, Task.Delay(16));

            if (!initialization.IsCompleted)
            {
                progress = Math.Min(
                    92,
                    progress + Math.Max(0.03, (92 - progress) * 0.005)
                );
                splash.UpdateProgress(progress);
            }
        }

        await initialization;

        var completionStart = progress;
        const int completionFrames = 18;

        for (var frame = 1; frame <= completionFrames; frame++)
        {
            var position = frame / (double)completionFrames;
            var easedPosition = 1 - Math.Pow(1 - position, 3);
            var completionProgress = completionStart
                + ((100 - completionStart) * easedPosition);

            splash.UpdateProgress(completionProgress);
            await Task.Delay(16);
        }

        await Task.Delay(80);

        MainWindow = mainWindow;
        mainWindow.Show();
        splash.Close();
    }
}
