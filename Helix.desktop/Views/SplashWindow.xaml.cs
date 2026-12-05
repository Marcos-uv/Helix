using System.Windows;

namespace Helix.Desktop.Views;

public partial class SplashWindow : Window
{
    public SplashWindow()
    {
        InitializeComponent();
    }

    public void UpdateProgress(double value)
    {
        var progress = Math.Clamp(value, 0, 100);
        var label = $"{Math.Round(progress):0}%";

        ProgressLeft.Text = label;
        ProgressRight.Text = label;
        var fillHeight = 112 * (progress / 100);
        var labelOffset = 12 + ((112 - fillHeight) / 2);

        HelixFillMask.Height = fillHeight;
        ProgressLeftOffset.Y = labelOffset;
        ProgressRightOffset.Y = labelOffset;
    }
}
