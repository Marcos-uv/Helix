using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Helix.Desktop.Services;

public class HelixApiClient
{
    private readonly HttpClient _httpClient;
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    public HelixApiClient()
    {
        _httpClient = new HttpClient
        {
            BaseAddress = new Uri("http://127.0.0.1:8001/")
        };
    }

    public async Task<bool> WaitUntilAvailableAsync(
        TimeSpan timeout,
        CancellationToken cancellationToken = default)
    {
        var deadline = DateTime.UtcNow + timeout;

        while (DateTime.UtcNow < deadline)
        {
            cancellationToken.ThrowIfCancellationRequested();

            try
            {
                using var attempt = CancellationTokenSource.CreateLinkedTokenSource(
                    cancellationToken
                );
                attempt.CancelAfter(TimeSpan.FromSeconds(1));

                using var response = await _httpClient.GetAsync(
                    "status",
                    attempt.Token
                );

                if (response.IsSuccessStatusCode)
                    return true;
            }
            catch (HttpRequestException)
            {
                // O backend ainda está subindo.
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                // Uma tentativa individual expirou; tenta novamente até o prazo geral.
            }

            await Task.Delay(250, cancellationToken);
        }

        return false;
    }

    public async Task<HelixChatResponse?> SendMessageAsync(
        string message,
        int? conversationId = null)
    {
        var payload = new
        {
            message,
            voice_mode = false,
            conversation_id = conversationId
        };

        using var response = await _httpClient.PostAsJsonAsync("chat", payload);

        response.EnsureSuccessStatusCode();

        var json = await response.Content.ReadAsStringAsync();

        return JsonSerializer.Deserialize<HelixChatResponse>(json, JsonOptions);
    }

    public async Task<IReadOnlyList<HelixConversationSummary>>
        GetConversationsAsync()
    {
        using var response = await _httpClient.GetAsync(
            "conversations?space=private"
        );

        response.EnsureSuccessStatusCode();

        var json = await response.Content.ReadAsStringAsync();
        var result = JsonSerializer.Deserialize<HelixConversationListResponse>(
            json,
            JsonOptions
        );

        return result?.Conversations ?? [];
    }

    public async Task<HelixConversationMessagesResponse?>
        GetConversationMessagesAsync(int conversationId)
    {
        using var response = await _httpClient.GetAsync(
            $"conversations/{conversationId}/messages?space=private"
        );

        response.EnsureSuccessStatusCode();

        var json = await response.Content.ReadAsStringAsync();
        return JsonSerializer.Deserialize<HelixConversationMessagesResponse>(
            json,
            JsonOptions
        );
    }

    public async Task RenameConversationAsync(
        int conversationId,
        string title)
    {
        using var response = await _httpClient.PatchAsJsonAsync(
            $"conversations/{conversationId}",
            new { title }
        );

        response.EnsureSuccessStatusCode();
    }

    public async Task ArchiveConversationAsync(int conversationId)
    {
        using var response = await _httpClient.DeleteAsync(
            $"conversations/{conversationId}"
        );

        response.EnsureSuccessStatusCode();
    }
}

public class HelixChatResponse
{
    public string? Response { get; set; }

    [JsonPropertyName("speech_response")]
    public string? SpeechResponse { get; set; }

    [JsonPropertyName("conversation_id")]
    public int? ConversationId { get; set; }

    public string? Provider { get; set; }

    public string? Model { get; set; }
}

public class HelixConversationListResponse
{
    public List<HelixConversationSummary> Conversations { get; set; } = [];
}

public class HelixConversationSummary
{
    public int Id { get; set; }

    public string Title { get; set; } = string.Empty;
}

public class HelixConversationMessagesResponse
{
    public HelixConversationSummary? Conversation { get; set; }

    public List<HelixConversationMessage> Messages { get; set; } = [];
}

public class HelixConversationMessage
{
    [JsonPropertyName("user_message")]
    public string? UserMessage { get; set; }

    [JsonPropertyName("ai_response")]
    public string? AiResponse { get; set; }
}
