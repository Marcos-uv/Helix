using System.Windows;
using System.Windows.Input;

namespace Helix.Desktop.Views;

public partial class RenameConversationDialog : Window
{
    public RenameConversationDialog(string currentTitle)
    {
        InitializeComponent();
        TitleInput.Text = currentTitle;

        Loaded += (_, _) =>
        {
            TitleInput.Focus();
            TitleInput.SelectAll();
        };
    }

    public string NewTitle => TitleInput.Text.Trim();

    private void SaveButton_Click(object sender, RoutedEventArgs e)
    {
        if (string.IsNullOrWhiteSpace(NewTitle))
        {
            ValidationMessage.Text = "Digite um título para a conversa.";
            ValidationMessage.Visibility = Visibility.Visible;
            TitleInput.Focus();
            return;
        }

        DialogResult = true;
    }

    private void TitleBar_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        DragMove();
    }
}
