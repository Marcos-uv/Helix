using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Net.Http;
using System.Runtime.CompilerServices;
using System.Windows.Data;
using Helix.Desktop.Models;
using Helix.Desktop.Services;

namespace Helix.Desktop.ViewModels;

public class MainViewModel : INotifyPropertyChanged
{
    private readonly HelixApiClient _apiClient = new();
    private int? _conversationId;
    private int _conversationLoadVersion;
    private Conversation? _selectedConversation;
    private string _messageText = string.Empty;
    private bool _isSending;
    private string _statusText = "Pronta";
    private string _conversationSearch = string.Empty;
    private string _modelLabel = "Modelo definido pelo backend";
    private bool _refreshingSettings;

    public string ModelLabel => _modelLabel;

    public void UpdateSettings(HelixSettings settings)
    {
        _modelLabel = $"{(settings.Provider == "openai" ? "OpenAI" : "Ollama")} · {settings.ActiveModel}";
        OnPropertyChanged(nameof(ModelLabel));
    }

    public async Task RefreshSettingsAsync()
    {
        if (_refreshingSettings) return;
        _refreshingSettings = true;
        try
        {
            using var client = new HelixSettingsClient();
            var settings = await client.GetAsync();
            if (settings != null) UpdateSettings(settings);
        }
        catch { }
        finally { _refreshingSettings = false; }
    }

    public MainViewModel()
    {
        ConversationsView = CollectionViewSource.GetDefaultView(Conversations);
        ConversationsView.Filter = FilterConversation;
    }

    public ObservableCollection<Conversation> Conversations { get; } = new();

    public ICollectionView ConversationsView { get; }

    public ObservableCollection<ChatMessage> Messages { get; } = new();

    public string ConversationSearch
    {
        get => _conversationSearch;
        set
        {
            if (_conversationSearch == value)
                return;

            _conversationSearch = value;
            OnPropertyChanged();
            ConversationsView.Refresh();
        }
    }

    public bool HasMessages => Messages.Count > 0;

    public string CurrentConversationTitle =>
        SelectedConversation?.Title ?? "Nova conversa";

    public bool IsSending
    {
        get => _isSending;
        private set
        {
            if (_isSending == value)
                return;

            _isSending = value;
            OnPropertyChanged();
        }
    }

    public string StatusText
    {
        get => _statusText;
        private set
        {
            if (_statusText == value)
                return;

            _statusText = value;
            OnPropertyChanged();
        }
    }

    public Conversation? SelectedConversation
    {
        get => _selectedConversation;
        set
        {
            if (_selectedConversation?.Id == value?.Id)
                return;

            _selectedConversation = value;
            OnPropertyChanged();
            OnPropertyChanged(nameof(CurrentConversationTitle));

            if (value != null)
            {
                _ = LoadConversationAsync(value);
            }
        }
    }

    public string MessageText
    {
        get => _messageText;
        set
        {
            _messageText = value;
            OnPropertyChanged();
        }
    }

    public async Task InitializeAsync()
    {
        try
        {
            var backendAvailable = await _apiClient.WaitUntilAvailableAsync(
                TimeSpan.FromSeconds(8)
            );

            if (!backendAvailable)
            {
                throw new HttpRequestException(
                    "O backend da Helix não respondeu na porta 8001."
                );
            }

            var conversations = await _apiClient.GetConversationsAsync();

            Conversations.Clear();

            foreach (var conversation in conversations)
            {
                Conversations.Add(new Conversation
                {
                    Id = conversation.Id,
                    Title = conversation.Title
                });
            }

            if (Conversations.Count == 0)
            {
                _conversationId = null;
                Messages.Clear();
                NotifyMessagesChanged();
                return;
            }

            _selectedConversation = Conversations[0];
            OnPropertyChanged(nameof(SelectedConversation));
            OnPropertyChanged(nameof(CurrentConversationTitle));
            await LoadConversationAsync(_selectedConversation);
        }
        catch (Exception ex)
        {
            Messages.Clear();
            Messages.Add(new ChatMessage
            {
                Author = "Sistema",
                Content = $"Erro ao carregar conversas: {ex.Message}"
            });
            StatusText = "Backend indisponível";
            NotifyMessagesChanged();
        }
    }

    private async Task LoadConversationAsync(Conversation conversation)
    {
        var loadVersion = ++_conversationLoadVersion;

        try
        {
            var result = await _apiClient.GetConversationMessagesAsync(
                conversation.Id
            );

            if (loadVersion != _conversationLoadVersion || result == null)
                return;

            _conversationId = conversation.Id;
            Messages.Clear();

            foreach (var item in result.Messages)
            {
                if (!string.IsNullOrWhiteSpace(item.UserMessage))
                {
                    Messages.Add(new ChatMessage
                    {
                        Author = "Você",
                        Content = item.UserMessage
                    });
                }

                if (!string.IsNullOrWhiteSpace(item.AiResponse))
                {
                    Messages.Add(new ChatMessage
                    {
                        Author = "Helix",
                        Content = item.AiResponse
                    });
                }
            }

            StatusText = "Pronta";
            NotifyMessagesChanged();
        }
        catch (Exception ex)
        {
            if (loadVersion != _conversationLoadVersion)
                return;

            Messages.Clear();
            Messages.Add(new ChatMessage
            {
                Author = "Sistema",
                Content = $"Erro ao carregar a conversa: {ex.Message}"
            });
            StatusText = "Erro ao carregar";
            NotifyMessagesChanged();
        }
    }

    public void StartNewConversation()
    {
        _conversationLoadVersion++;
        _conversationId = null;
        _selectedConversation = null;
        MessageText = string.Empty;
        Messages.Clear();
        StatusText = "Pronta";

        OnPropertyChanged(nameof(SelectedConversation));
        OnPropertyChanged(nameof(CurrentConversationTitle));
        NotifyMessagesChanged();
    }

    public async Task RenameConversationAsync(
        Conversation conversation,
        string title)
    {
        var cleanTitle = title.Trim();

        if (string.IsNullOrWhiteSpace(cleanTitle))
            throw new ArgumentException("O título não pode ficar vazio.");

        await _apiClient.RenameConversationAsync(conversation.Id, cleanTitle);

        conversation.Title = cleanTitle;
        ConversationsView.Refresh();

        if (SelectedConversation?.Id == conversation.Id)
            OnPropertyChanged(nameof(CurrentConversationTitle));

        StatusText = "Conversa renomeada";
    }

    public async Task ArchiveConversationAsync(Conversation conversation)
    {
        await _apiClient.ArchiveConversationAsync(conversation.Id);

        var wasSelected = SelectedConversation?.Id == conversation.Id;
        Conversations.Remove(conversation);

        if (!wasSelected)
        {
            StatusText = "Conversa arquivada";
            return;
        }

        _conversationLoadVersion++;
        _conversationId = null;
        _selectedConversation = null;
        OnPropertyChanged(nameof(SelectedConversation));
        OnPropertyChanged(nameof(CurrentConversationTitle));

        if (Conversations.Count > 0)
        {
            SelectedConversation = Conversations[0];
        }
        else
        {
            Messages.Clear();
            NotifyMessagesChanged();
        }

        StatusText = "Conversa arquivada";
    }

    public async Task SendMessageAsync()
    {
        if (IsSending || string.IsNullOrWhiteSpace(MessageText))
            return;

        var userMessage = MessageText.Trim();

        Messages.Add(new ChatMessage
        {
            Author = "Você",
            Content = userMessage
        });
        NotifyMessagesChanged();

        MessageText = string.Empty;
        IsSending = true;
        StatusText = "Helix está pensando…";

        try
        {
            var result = await _apiClient.SendMessageAsync(
                userMessage,
                _conversationId
            );

            if (result == null)
            {
                Messages.Add(new ChatMessage
                {
                    Author = "Sistema",
                    Content = "A Helix não retornou uma resposta."
                });
                NotifyMessagesChanged();

                return;
            }

            if (result.ConversationId.HasValue)
            {
                _conversationId = result.ConversationId;

                if (SelectedConversation == null)
                {
                    var title = userMessage.Length > 42
                        ? $"{userMessage[..42]}…"
                        : userMessage;

                    var conversation = new Conversation
                    {
                        Id = result.ConversationId.Value,
                        Title = title
                    };

                    Conversations.Insert(0, conversation);
                    _selectedConversation = conversation;
                    OnPropertyChanged(nameof(SelectedConversation));
                    OnPropertyChanged(nameof(CurrentConversationTitle));
                }
            }

            Messages.Add(new ChatMessage
            {
                Author = "Helix",
                Content = result.Response ?? "Resposta vazia."
            });
            NotifyMessagesChanged();
        }
        catch (Exception ex)
        {
            Messages.Add(new ChatMessage
            {
                Author = "Sistema",
                Content = $"Erro ao falar com a Helix: {ex.Message}"
            });
            StatusText = "Falha na conexão";
            NotifyMessagesChanged();
        }
        finally
        {
            IsSending = false;

            if (StatusText == "Helix está pensando…")
                StatusText = "Pronta";
        }
    }

    private void NotifyMessagesChanged()
    {
        OnPropertyChanged(nameof(HasMessages));
    }

    private bool FilterConversation(object item)
    {
        if (item is not Conversation conversation)
            return false;

        if (string.IsNullOrWhiteSpace(ConversationSearch))
            return true;

        return conversation.Title.Contains(
            ConversationSearch.Trim(),
            StringComparison.CurrentCultureIgnoreCase
        );
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    protected void OnPropertyChanged(
        [CallerMemberName] string? propertyName = null)
    {
        PropertyChanged?.Invoke(
            this,
            new PropertyChangedEventArgs(propertyName)
        );
    }
}
