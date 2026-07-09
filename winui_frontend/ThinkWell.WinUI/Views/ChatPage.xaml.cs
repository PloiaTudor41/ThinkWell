using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using System.Collections.ObjectModel;
using System.Threading.Tasks;
using ThinkWell.WinUI.Services; // generated gRPC client lives here

namespace ThinkWell.WinUI.Views;

public sealed partial class ChatPage : UserControl
{
    private readonly ThinkWellUI.ThinkWellUIClient _client;
    public ObservableCollection<ChatMessageViewModel> Messages { get; } = new();

    public ChatPage()
    {
        this.InitializeComponent();
        DataContext = this;
        // Assuming the gRPC channel is created once in App.xaml.cs and injected.
        var channel = Grpc.Net.Client.GrpcChannel.ForAddress("http://localhost:50051");
        _client = new ThinkWellUI.ThinkWellUIClient(channel);
        _ = LoadHistoryAsync();
    }

    private async Task LoadHistoryAsync()
    {
        var resp = await _client.GetChatHistoryAsync(new ThinkWellUI.GetChatHistoryRequest());
        foreach (var msg in resp.History)
        {
            Messages.Add(new ChatMessageViewModel(msg));
        }
    }

    private async void OnSendClicked(object sender, RoutedEventArgs e)
    {
        var content = InputBox.Text?.Trim();
        if (string.IsNullOrEmpty(content)) return;
        InputBox.Text = string.Empty;
        var resp = await _client.SendMessageAsync(new ThinkWellUI.SendMessageRequest { Content = content });
        Messages.Clear();
        foreach (var msg in resp.History)
        {
            Messages.Add(new ChatMessageViewModel(msg));
        }
    }
}

public class ChatMessageViewModel
{
    public string Role { get; }
    public string Content { get; }
    public string Timestamp { get; }

    public ChatMessageViewModel(ThinkWellUI.ChatMessage msg)
    {
        Role = msg.Role;
        Content = msg.Content;
        // Convert epoch ms to local time string
        var dt = System.DateTimeOffset.FromUnixTimeMilliseconds(msg.Timestamp).ToLocalTime();
        Timestamp = dt.ToString("g");
    }
}
