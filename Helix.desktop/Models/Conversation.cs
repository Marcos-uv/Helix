using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace Helix.Desktop.Models;

public class Conversation : INotifyPropertyChanged
{
    private string _title = string.Empty;

    public int Id { get; set; }

    public string Title
    {
        get => _title;
        set
        {
            if (_title == value)
                return;

            _title = value;
            OnPropertyChanged();
        }
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    private void OnPropertyChanged([CallerMemberName] string? propertyName = null)
    {
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
    }
}
