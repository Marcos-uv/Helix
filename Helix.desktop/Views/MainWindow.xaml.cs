using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Threading;
using Helix.Desktop.Models;
using Helix.Desktop.ViewModels;
using Helix.Desktop.Services;

namespace Helix.Desktop.Views;

public partial class MainWindow : Window
{
    private const double CompactLayoutWidth = 1050;

    private readonly MainViewModel _viewModel;
    private SettingsPanel? _settingsPanel;
    private bool _wideSidebarVisible = true;
    private bool _compactShowingSidebar;
    private bool _isCompactLayout;

    public MainWindow()
    {
        InitializeComponent();
        NativeWindowAppearance.Attach(this);

        _viewModel = new MainViewModel();
        DataContext = _viewModel;
        Loaded += (_, _) => MessageInput.Focus();
        Closed += (_, _) => _settingsPanel?.Dispose();
        _viewModel.Messages.CollectionChanged += (_, _) => ScrollToLatestMessage();
        Activated += async (_, _) => await _viewModel.RefreshSettingsAsync();
    }

    public async Task InitializeAsync()
    {
        await _viewModel.InitializeAsync();
    }

    private void Settings_Click(object sender, RoutedEventArgs e)
    {
        if (_settingsPanel == null)
        {
            _settingsPanel = new SettingsPanel();
            _settingsPanel.SettingsApplied += settings => _viewModel.UpdateSettings(settings);
            _settingsPanel.CloseRequested += () => CloseSettings();
            SettingsHost.Content = _settingsPanel;
        }
        ConversationHeader.Visibility = Visibility.Collapsed;
        ConversationBody.Visibility = Visibility.Collapsed;
        SettingsHost.Visibility = Visibility.Visible;
        ShowMainPanelInCompactMode();
        _settingsPanel.Focus();
    }

    private bool CloseSettings()
    {
        if (_settingsPanel == null) return true;
        if (!_settingsPanel.CanClose) return false;
        SettingsHost.Visibility = Visibility.Collapsed;
        _settingsPanel.Dispose();
        SettingsHost.Content = null;
        _settingsPanel = null;
        ConversationHeader.Visibility = Visibility.Visible;
        ConversationBody.Visibility = Visibility.Visible;
        MessageInput.Focus();
        return true;
    }

    private async void SendButton_Click(object sender, RoutedEventArgs e)
    {
        await _viewModel.SendMessageAsync();
        MessageInput.Focus();
    }

    private void NewConversation_Click(object sender, RoutedEventArgs e)
    {
        if (!CloseSettings()) return;
        _viewModel.StartNewConversation();
        ShowMainPanelInCompactMode();
        MessageInput.Focus();
    }

    private void FocusHistoryButton_Click(object sender, RoutedEventArgs e)
    {
        ConversationSearchBox.Focus();
        ConversationSearchBox.SelectAll();
    }

    private void SuggestionButton_Click(object sender, RoutedEventArgs e)
    {
        if (sender is not FrameworkElement { Tag: string prompt })
            return;

        _viewModel.MessageText = prompt;
        MessageInput.Focus();
        MessageInput.CaretIndex = MessageInput.Text.Length;
    }

    private async void RenameConversationMenuItem_Click(
        object sender,
        RoutedEventArgs e)
    {
        if (sender is FrameworkElement { DataContext: Conversation conversation })
            await RenameConversationAsync(conversation);
    }

    private async void ArchiveConversationMenuItem_Click(
        object sender,
        RoutedEventArgs e)
    {
        if (sender is FrameworkElement { DataContext: Conversation conversation })
            await ArchiveConversationAsync(conversation);
    }

    private async void ConversationsList_MouseDoubleClick(
        object sender,
        MouseButtonEventArgs e)
    {
        if (ConversationsList.SelectedItem is Conversation conversation)
            await RenameConversationAsync(conversation);
    }

    private void ConversationsList_SelectionChanged(
        object sender,
        SelectionChangedEventArgs e)
    {
        if (e.AddedItems.Count > 0)
        {
            CloseSettings();
            ShowMainPanelInCompactMode();
        }
    }

    private async void MessageInput_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        var pressedKey = e.Key == Key.System ? e.SystemKey : e.Key;
        var isEnter = pressedKey == Key.Enter || pressedKey == Key.Return;

        if (!isEnter || Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))
            return;

        e.Handled = true;
        MessageInput.GetBindingExpression(TextBox.TextProperty)?.UpdateSource();
        await _viewModel.SendMessageAsync();
        MessageInput.Focus();
    }

    private async void Window_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Escape && _settingsPanel != null)
        {
            e.Handled = true;
            CloseSettings();
            return;
        }
        if (e.Key == Key.N && Keyboard.Modifiers.HasFlag(ModifierKeys.Control))
        {
            e.Handled = true;
            if (!CloseSettings()) return;
            _viewModel.StartNewConversation();
            MessageInput.Focus();
            return;
        }

        if (e.Key == Key.F && Keyboard.Modifiers.HasFlag(ModifierKeys.Control))
        {
            e.Handled = true;
            ConversationSearchBox.Focus();
            ConversationSearchBox.SelectAll();
            return;
        }

        if (!ConversationsList.IsKeyboardFocusWithin ||
            ConversationsList.SelectedItem is not Conversation conversation)
        {
            return;
        }

        if (e.Key == Key.F2)
        {
            e.Handled = true;
            await RenameConversationAsync(conversation);
        }
        else if (e.Key == Key.Delete)
        {
            e.Handled = true;
            await ArchiveConversationAsync(conversation);
        }
    }

    private async Task RenameConversationAsync(Conversation conversation)
    {
        var dialog = new RenameConversationDialog(conversation.Title)
        {
            Owner = this
        };

        if (dialog.ShowDialog() != true)
            return;

        try
        {
            await _viewModel.RenameConversationAsync(
                conversation,
                dialog.NewTitle
            );
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                this,
                $"Não foi possível renomear a conversa.\n\n{ex.Message}",
                "Helix",
                MessageBoxButton.OK,
                MessageBoxImage.Error
            );
        }
    }

    private async Task ArchiveConversationAsync(Conversation conversation)
    {
        var confirmation = MessageBox.Show(
            this,
            $"Excluir a conversa ‘{conversation.Title}’?\n\nEla será removida da lista de conversas.",
            "Excluir conversa",
            MessageBoxButton.YesNo,
            MessageBoxImage.Warning
        );

        if (confirmation != MessageBoxResult.Yes)
            return;

        try
        {
            await _viewModel.ArchiveConversationAsync(conversation);
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                this,
                $"Não foi possível excluir a conversa.\n\n{ex.Message}",
                "Helix",
                MessageBoxButton.OK,
                MessageBoxImage.Error
            );
        }
    }

    private void SidebarToggleButton_Click(object sender, RoutedEventArgs e)
    {
        if (_isCompactLayout)
            _compactShowingSidebar = !_compactShowingSidebar;
        else
            _wideSidebarVisible = !_wideSidebarVisible;

        ApplyResponsiveLayout();
    }

    private void Window_SizeChanged(object sender, SizeChangedEventArgs e)
    {
        var compact = ActualWidth < CompactLayoutWidth;

        if (compact != _isCompactLayout)
        {
            _isCompactLayout = compact;

            if (compact)
                _compactShowingSidebar = false;
        }

        ApplyResponsiveLayout();
    }

    private void ApplyResponsiveLayout()
    {
        if (SidebarColumn == null || MainColumn == null ||
            SidebarPanel == null || MainPanel == null)
        {
            return;
        }

        if (_isCompactLayout)
        {
            SidebarPanel.Visibility = _compactShowingSidebar
                ? Visibility.Visible
                : Visibility.Collapsed;
            MainPanel.Visibility = _compactShowingSidebar
                ? Visibility.Collapsed
                : Visibility.Visible;
            SidebarColumn.Width = _compactShowingSidebar
                ? new GridLength(1, GridUnitType.Star)
                : new GridLength(0);
            MainColumn.Width = _compactShowingSidebar
                ? new GridLength(0)
                : new GridLength(1, GridUnitType.Star);
            return;
        }

        SidebarPanel.Visibility = _wideSidebarVisible
            ? Visibility.Visible
            : Visibility.Collapsed;
        MainPanel.Visibility = Visibility.Visible;
        SidebarColumn.Width = _wideSidebarVisible
            ? new GridLength(276)
            : new GridLength(0);
        MainColumn.Width = new GridLength(1, GridUnitType.Star);
    }

    private void ShowMainPanelInCompactMode()
    {
        if (!_isCompactLayout)
            return;

        _compactShowingSidebar = false;
        ApplyResponsiveLayout();
    }

    private void ScrollToLatestMessage()
    {
        if (_viewModel.Messages.Count == 0)
            return;

        Dispatcher.BeginInvoke(() =>
        {
            MessagesList.ScrollIntoView(_viewModel.Messages[^1]);
        }, DispatcherPriority.Background);
    }
}
