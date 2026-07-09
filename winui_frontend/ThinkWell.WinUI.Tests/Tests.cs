using Microsoft.VisualStudio.TestTools.UnitTesting;
using Grpc.Net.Client;
using System.Threading.Tasks;
using ThinkWell.WinUI;
using ThinkWell.WinUI.ThinkWellUI;

namespace ThinkWell.WinUI.Tests;

[TestClass]
public class RpcTests
{
    private const string ServerAddress = "http://localhost:50051";

    [TestMethod]
    public async Task GetChatHistory_ReturnsHistory()
    {
        // Assumes the Python RPC server is already running on the same port.
        using var channel = GrpcChannel.ForAddress(ServerAddress);
        var client = new ThinkWellUI.ThinkWellUIClient(channel);
        var resp = await client.GetChatHistoryAsync(new GetChatHistoryRequest());
        Assert.IsNotNull(resp);
        // The response may be empty initially – just ensure the call succeeded.
        Assert.IsTrue(resp.History.Count >= 0);
    }
}
