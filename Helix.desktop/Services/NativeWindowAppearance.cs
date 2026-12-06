using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

namespace Helix.Desktop.Services;

internal static class NativeWindowAppearance
{
    public static void Attach(Window window)
    {
        window.SourceInitialized += (_, _) =>
        {
            // Only caption color is customized. Windows owns sizing, caption
            // buttons, the system menu, snap, monitor/DPI handling and taskbar.
            if (OperatingSystem.IsWindowsVersionAtLeast(10, 0, 22000))
            {
                int dark = 1;
                DwmSetWindowAttribute(new WindowInteropHelper(window).Handle,
                    20, ref dark, sizeof(int));
            }
        };
    }

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute,
        ref int value, int size);
}
