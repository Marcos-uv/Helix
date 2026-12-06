using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Threading;
using Microsoft.Win32;
using System.IO;
using Helix.Desktop.Services;

namespace Helix.Desktop.Views;

public partial class SettingsPanel : UserControl, IDisposable
{
    private readonly HelixSettingsClient _client = new();
    private HelixSettings? _settings;
    private string _draftProvider = "openai";
    private bool _busy;
    private bool _saving;
    private bool _disposed;
    private int _catalogVersion;
    private bool _refreshing;
    private bool _refreshingLogs;
    private readonly DispatcherTimer _timer = new() { Interval = TimeSpan.FromSeconds(3) };
    public event Action<HelixSettings>? SettingsApplied;
    public event Action? CloseRequested;
    public bool CanClose => !_saving;

    public SettingsPanel()
    {
        InitializeComponent();
        Loaded += async (_, _) => await LoadAsync();
        _timer.Tick += async (_, _) =>
        {
            await RefreshOverviewAsync();
            if (!_disposed && SettingsForm.SelectedIndex == 5) await RefreshLogsAsync();
        };
    }

    private void SetBusy(bool busy, string message)
    {
        if (_disposed) return;
        _busy = busy;
        SettingsForm.IsEnabled = !busy && _settings != null;
        SaveButton.IsEnabled = !busy && _settings != null;
        RestoreButton.IsEnabled = !busy && _settings != null;
        CloseButton.IsEnabled = !_saving;
        Progress.Visibility = busy ? Visibility.Visible : Visibility.Collapsed;
        Feedback.Foreground = new SolidColorBrush(Color.FromRgb(160, 160, 170));
        Feedback.Text = message;
    }

    private void ShowError(Exception error)
    {
        if (_disposed) return;
        Feedback.Foreground = new SolidColorBrush(Color.FromRgb(255, 151, 157));
        Feedback.Text = error is InvalidOperationException ? error.Message :
            "Não foi possível conectar ao backend. Confira se ele está ligado e tente abrir as configurações novamente.";
    }

    private async Task LoadAsync()
    {
        SetBusy(true, "Consultando as configurações da Helix…");
        try
        {
            _settings = await _client.GetAsync() ?? throw new InvalidOperationException("O backend não retornou as configurações.");
            if (_disposed) return;
            _draftProvider = _settings.Provider;
            ProviderInput.SelectedValue = _draftProvider;
            ModelInput.Text = CurrentModel;
            MutedInput.IsChecked = _settings.Muted;
            ProfileInput.SelectedValue = _settings.AccessProfile;
            VoiceMutedInput.IsChecked = _settings.VoiceMuted;
            VolumeInput.Value = _settings.VoiceVolume * 100;
            VoiceInput.Text = _settings.Voice;
            ObsidianInput.IsChecked = _settings.ObsidianEnabled;
            UpdateActiveLabel();
            await RefreshModelsAsync();
            SetBusy(false, "As alterações valem a partir da próxima mensagem.");
            await RefreshOverviewAsync();
            await RefreshLogsAsync();
            _timer.Start();
        }
        catch (Exception error) { ActiveSetting.Text = "Backend indisponível"; SetBusy(false, ""); ShowError(error); }
    }

    private string CurrentModel => _draftProvider == "openai" ? _settings!.OpenaiModel : _settings!.OllamaModel;

    private void CaptureModel()
    {
        if (_settings == null) return;
        if (_draftProvider == "openai") _settings.OpenaiModel = ModelInput.Text.Trim();
        else _settings.OllamaModel = ModelInput.Text.Trim();
    }

    private async void Provider_Changed(object sender, SelectionChangedEventArgs e)
    {
        if (_settings == null || _busy) return;
        CaptureModel();
        _draftProvider = ProviderInput.SelectedValue as string ?? "openai";
        ModelInput.ItemsSource = null;
        ModelInput.Text = CurrentModel;
        Feedback.Text = "Escolha o modelo e salve para aplicar em todas as interfaces.";
        await RefreshModelsAsync();
    }

    private async Task RefreshModelsAsync()
    {
        int version = ++_catalogVersion;
        var provider = _draftProvider;
        RefreshButton.IsEnabled = false;
        ModelHint.Text = "Consultando modelos disponíveis…";
        try
        {
            var catalog = await _client.ModelsAsync(provider);
            if (version != _catalogVersion) return;
            var text = ModelInput.Text;
            ModelInput.ItemsSource = catalog?.Models;
            ModelInput.Text = text;
            ModelHint.Text = catalog?.Message ?? "Lista indisponível. Você pode informar o nome do modelo.";
        }
        catch
        {
            if (version == _catalogVersion) ModelHint.Text = "Lista indisponível. Você pode informar o nome do modelo e testar a conexão.";
        }
        finally { if (version == _catalogVersion) RefreshButton.IsEnabled = true; }
    }

    private HelixSettings Draft()
    {
        CaptureModel();
        if (string.IsNullOrWhiteSpace(CurrentModel)) throw new InvalidOperationException("Escolha ou digite o nome do modelo.");
        return new HelixSettings { Provider = _draftProvider, OpenaiModel = _settings!.OpenaiModel,
            OllamaModel = _settings.OllamaModel, Muted = MutedInput.IsChecked == true,
            AccessProfile = ProfileInput.SelectedValue as string ?? "private",
            VoiceMuted = VoiceMutedInput.IsChecked == true, VoiceVolume = VolumeInput.Value / 100,
            Voice = VoiceInput.Text.Trim(), ObsidianEnabled = ObsidianInput.IsChecked == true };
    }

    private async void Refresh_Click(object sender, RoutedEventArgs e) => await RefreshModelsAsync();

    private async void Test_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var draft = Draft();
            SetBusy(true, draft.Provider == "ollama" ? "Preparando o modelo local. A primeira carga pode levar alguns minutos…" : "Verificando a conexão com a OpenAI…");
            var message = await _client.TestAsync(draft);
            SetBusy(false, message + " A configuração ativa ainda não foi alterada.");
            await RefreshModelsAsync();
        }
        catch (Exception error) { SetBusy(false, ""); ShowError(error); }
    }

    private async void Save_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var draft = Draft();
            _saving = true;
            SetBusy(true, "Validando e aplicando a configuração. Aguarde a confirmação…");
            _settings = await _client.SaveAsync(draft);
            SettingsApplied?.Invoke(_settings);
            UpdateActiveLabel();
            _saving = false;
            SetBusy(false, "Configurações salvas. As próximas mensagens já usam essa escolha.");
        }
        catch (Exception error) { _saving = false; SetBusy(false, ""); ShowError(error); }
    }

    private void UpdateActiveLabel() => ActiveSetting.Text =
        $"Ativo: {(_settings!.Provider == "openai" ? "OpenAI" : "Ollama")} · {_settings.ActiveModel}";

    public void Dispose()
    {
        _disposed = true;
        _timer.Stop();
        ++_catalogVersion;
        _client.Dispose();
    }

    private async Task RefreshOverviewAsync()
    {
        if (_disposed || _refreshing || !IsVisible) return;
        _refreshing = true;
        try
        {
            var state = await _client.ReadAsync<SessionOverview>("overview");
            if (_disposed || state == null) return;
            SessionText.Text = $"Sessão: {state.SessionId}\nInício: {state.StartedAt.ToLocalTime():dd/MM/yyyy HH:mm:ss}\nTempo ligado: {TimeSpan.FromSeconds(state.UptimeSeconds):hh\\:mm\\:ss}\nMensagens: {state.Messages} · Solicitações com erro: {state.Errors}\nResposta média: {state.AverageResponseMs / 1000:F2} s";
            IntegrationsText.Text = string.Join("\n\n", state.Integrations.Select(item =>
                $"{(item.Key == "database" ? "Banco de dados" : item.Key == "twitch" ? "Twitch" : "Obsidian")}: {item.Value.State}\n{item.Value.Detail}"));
            var queues = state.LocalAudio.Select(item => $"Áudio do PC (processo {item.Pid}): {item.State} · pendentes: {item.Pending}")
                .Concat(state.WebAudio.Select(item => $"Áudio da web: {item.State}"));
            QueueText.Text = queues.Any() ? string.Join("\n", queues) : "Nenhuma reprodução registrada.";
            ResourcesText.Text = $"Memória do backend: {state.BackendMemoryMb:F0} MB\nRAM total do PC em uso: {state.SystemMemoryPercent:F0}%\nTokens de entrada: {state.InputTokens:N0} · saída: {state.OutputTokens:N0}\nTokens de raciocínio informados: {state.ReasoningTokens:N0}\nOllama: {state.OllamaState}\n" +
                (state.LoadedModels.Count == 0 ? "Nenhum modelo local carregado informado." : string.Join("\n", state.LoadedModels.Select(model => $"{model.Name}: {model.MemoryMb:F0} MB · VRAM {model.VramMb:F0} MB")));
        }
        catch { if (!_disposed) IntegrationsText.Text = "Não foi possível atualizar os estados. Confira se o backend continua ligado."; }
        finally { _refreshing = false; }
    }

    private string LogQuery => $"?level={Uri.EscapeDataString(LogLevel.SelectedValue as string ?? "")}&query={Uri.EscapeDataString(LogSearch.Text)}";

    private async Task RefreshLogsAsync()
    {
        if (_disposed || _refreshingLogs) return;
        _refreshingLogs = true;
        try
        {
            var logs = await _client.ReadAsync<SessionLogs>("logs" + LogQuery);
            if (!_disposed) LogsGrid.ItemsSource = logs?.Entries;
        }
        catch (Exception error) { ShowError(error); }
        finally { _refreshingLogs = false; }
    }

    private async void Overview_Click(object sender, RoutedEventArgs e) => await RefreshOverviewAsync();
    private async void Logs_Click(object sender, RoutedEventArgs e) => await RefreshLogsAsync();

    private async void ExportLogs_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var text = await _client.ExportAsync(LogQuery);
            if (_disposed) return;
            var dialog = new SaveFileDialog { FileName = $"helix-{DateTime.Now:yyyyMMdd-HHmmss}.log", Filter = "Arquivo de log (*.log)|*.log|Texto (*.txt)|*.txt" };
            if (dialog.ShowDialog(Window.GetWindow(this)) == true)
            {
                await File.WriteAllTextAsync(dialog.FileName, text);
                Feedback.Text = "Logs filtrados exportados com credenciais ocultadas.";
            }
        }
        catch (Exception error) { ShowError(error); }
    }

    private async void Voices_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var catalog = await _client.ReadAsync<ModelCatalog>("voices");
            if (_disposed) return;
            var text = VoiceInput.Text;
            VoiceInput.ItemsSource = catalog?.Models;
            VoiceInput.Text = text;
            VoiceHint.Text = catalog?.Message;
        }
        catch (Exception error) { ShowError(error); }
    }

    private async Task RunActionAsync(string path)
    {
        try
        {
            Feedback.Text = await _client.ActionAsync(path);
            await RefreshOverviewAsync();
            await RefreshLogsAsync();
        }
        catch (Exception error) { ShowError(error); }
    }

    private async void VoiceTest_Click(object sender, RoutedEventArgs e) => await RunActionAsync("voice/test");
    private async void StopVoice_Click(object sender, RoutedEventArgs e) => await RunActionAsync("voice/stop");
    private async void ConnectTwitch_Click(object sender, RoutedEventArgs e) => await RunActionAsync("integrations/twitch/connect");
    private async void DisconnectTwitch_Click(object sender, RoutedEventArgs e) => await RunActionAsync("integrations/twitch/disconnect");

    private async void Restore_Click(object sender, RoutedEventArgs e)
    {
        _saving = true;
        SetBusy(true, "Restaurando os padrões definidos no backend…");
        try
        {
            await _client.ActionAsync("restore-defaults");
            await LoadAsync();
            if (_settings != null) SettingsApplied?.Invoke(_settings);
        }
        catch (Exception error) { _saving = false; SetBusy(false, ""); ShowError(error); return; }
        finally { _saving = false; CloseButton.IsEnabled = true; }
        SetBusy(false, "Padrões restaurados. Confira os valores exibidos.");
    }

    private void Close_Click(object sender, RoutedEventArgs e)
    {
        if (CanClose) CloseRequested?.Invoke();
    }
}
