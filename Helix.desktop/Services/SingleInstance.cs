using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Principal;

namespace Helix.Desktop.Services;

internal sealed class SingleInstance : IDisposable
{
    private readonly Mutex _mutex;
    public bool IsOwner { get; }

    public SingleInstance(string? instanceName = null)
    {
        string user = WindowsIdentity.GetCurrent().User?.Value ?? Environment.UserName;
        _mutex = new Mutex(true, instanceName ?? @"Local\Helix.Desktop." + user, out bool created);
        IsOwner = created;
    }

    public static void ActivateExisting()
    {
        using var current = Process.GetCurrentProcess();
        foreach (var process in Process.GetProcessesByName(current.ProcessName))
        {
            using (process)
            {
                if (process.Id == current.Id) continue;
                try
                {
                    if (process.SessionId != current.SessionId) continue;
                    var window = process.MainWindowHandle;
                    if (window == IntPtr.Zero) continue;
                    if (IsIconic(window)) ShowWindow(window, 9); // SW_RESTORE
                    var popup = GetLastActivePopup(window);
                    SetForegroundWindow(popup != IntPtr.Zero && IsWindowVisible(popup) ? popup : window);
                    return;
                }
                catch (System.ComponentModel.Win32Exception) { }
                catch (InvalidOperationException) { }
            }
        }
    }

    public void Dispose()
    {
        if (IsOwner) _mutex.ReleaseMutex();
        _mutex.Dispose();
    }

    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetForegroundWindow(IntPtr window);
    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool IsIconic(IntPtr window);
    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")]
    private static extern bool ShowWindow(IntPtr window, int command);
    [DllImport("user32.dll")]
    private static extern IntPtr GetLastActivePopup(IntPtr window);
}
