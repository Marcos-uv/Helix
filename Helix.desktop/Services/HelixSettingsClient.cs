using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;

namespace Helix.Desktop.Services;

public sealed class HelixSettingsClient : IDisposable
{
    private readonly HttpClient _client = new(new HttpClientHandler { UseProxy = false })
    {
        BaseAddress = new Uri("http://127.0.0.1:8001/"),
        Timeout = TimeSpan.FromMinutes(6)
    };
    private static readonly JsonSerializerOptions Json = new()
    {
        PropertyNameCaseInsensitive = true,
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower
    };

    public async Task<HelixSettings?> GetAsync()
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        return await _client.GetFromJsonAsync<HelixSettings>("admin/settings", Json, timeout.Token);
    }

    public async Task<ModelCatalog?> ModelsAsync(string provider)
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(20));
        return await _client.GetFromJsonAsync<ModelCatalog>($"admin/settings/models?provider={Uri.EscapeDataString(provider)}", Json, timeout.Token);
    }

    public async Task<HelixSettings> SaveAsync(HelixSettings settings)
    {
        using var response = await _client.PostAsJsonAsync("admin/settings", settings, Json);
        await CheckResponse(response);
        return await response.Content.ReadFromJsonAsync<HelixSettings>(Json)
            ?? throw new InvalidOperationException("O backend não confirmou as configurações.");
    }

    public async Task<string> TestAsync(HelixSettings settings)
    {
        using var response = await _client.PostAsJsonAsync("admin/settings/test", settings, Json);
        await CheckResponse(response);
        var result = await response.Content.ReadFromJsonAsync<ConnectionResult>(Json);
        return result?.Message ?? "Conexão verificada.";
    }

    public async Task<T?> ReadAsync<T>(string path)
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(12));
        using var response = await _client.GetAsync("admin/settings/" + path, timeout.Token);
        await CheckResponse(response);
        return await response.Content.ReadFromJsonAsync<T>(Json, timeout.Token);
    }

    public async Task<string> ActionAsync(string path)
    {
        using var response = await _client.PostAsJsonAsync("admin/settings/" + path, new { }, Json);
        await CheckResponse(response);
        return (await response.Content.ReadFromJsonAsync<ConnectionResult>(Json))?.Message ?? "Configurações restauradas.";
    }

    public async Task<string> ExportAsync(string query)
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(12));
        using var response = await _client.GetAsync("admin/settings/logs/export" + query, timeout.Token);
        await CheckResponse(response);
        return await response.Content.ReadAsStringAsync(timeout.Token);
    }

    private static async Task CheckResponse(HttpResponseMessage response)
    {
        if (response.IsSuccessStatusCode) return;
        var text = await response.Content.ReadAsStringAsync();
        try
        {
            using var body = JsonDocument.Parse(text);
            if (body.RootElement.TryGetProperty("detail", out var detail) && detail.ValueKind == JsonValueKind.String)
                throw new InvalidOperationException(detail.GetString());
        }
        catch (JsonException) { }
        throw new InvalidOperationException("Não foi possível aplicar a configuração. Confira os campos e tente novamente.");
    }

    public void Dispose() => _client.Dispose();
}

public sealed class HelixSettings
{
    public string Provider { get; set; } = "openai";
    public string OpenaiModel { get; set; } = "gpt-5-mini";
    public string OllamaModel { get; set; } = "qwen3.5:9b";
    public bool Muted { get; set; }
    public string AccessProfile { get; set; } = "private";
    public bool VoiceMuted { get; set; }
    public double VoiceVolume { get; set; } = .95;
    public string Voice { get; set; } = "pt-BR-FranciscaNeural";
    public bool ObsidianEnabled { get; set; } = true;
    public string ActiveModel { get; set; } = "";
}

public sealed class ModelCatalog
{
    public List<string> Models { get; set; } = [];
    public bool Available { get; set; }
    public string Message { get; set; } = "";
}

public sealed class ConnectionResult
{
    public string Message { get; set; } = "";
}

public sealed class ComponentState
{
    public string State { get; set; } = "";
    public string Detail { get; set; } = "";
    public int Pending { get; set; }
    public int Pid { get; set; }
}

public sealed class LoadedModel
{
    public string Name { get; set; } = "";
    public double MemoryMb { get; set; }
    public double VramMb { get; set; }
}

public sealed class SessionOverview
{
    public string SessionId { get; set; } = "";
    public DateTimeOffset StartedAt { get; set; }
    public double UptimeSeconds { get; set; }
    public int Messages { get; set; }
    public int Errors { get; set; }
    public long InputTokens { get; set; }
    public long OutputTokens { get; set; }
    public long ReasoningTokens { get; set; }
    public double AverageResponseMs { get; set; }
    public double BackendMemoryMb { get; set; }
    public double SystemMemoryPercent { get; set; }
    public string OllamaState { get; set; } = "";
    public Dictionary<string, ComponentState> Integrations { get; set; } = [];
    public List<LoadedModel> LoadedModels { get; set; } = [];
    public List<ComponentState> LocalAudio { get; set; } = [];
    public List<ComponentState> WebAudio { get; set; } = [];
}

public sealed class SessionLogEntry
{
    public DateTimeOffset Time { get; set; }
    public string LocalTime => Time.ToLocalTime().ToString("HH:mm:ss");
    public string Level { get; set; } = "";
    public string Component { get; set; } = "";
    public string Message { get; set; } = "";
}

public sealed class SessionLogs
{
    public List<SessionLogEntry> Entries { get; set; } = [];
}
