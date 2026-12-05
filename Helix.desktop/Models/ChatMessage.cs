namespace Helix.Desktop.Models;

public class ChatMessage
{
    public string Author { get; set; } = string.Empty;
    public string Content { get; set; } = string.Empty;

    public bool IsHelix => Author == "Helix";
    public bool IsUser => Author == "Você";
    public bool IsSystem => Author == "Sistema";
}
