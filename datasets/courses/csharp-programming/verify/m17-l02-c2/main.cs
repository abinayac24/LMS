using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;

int port = GetFreePort();
string baseUrl = $"http://127.0.0.1:{port}/";
using var listener = new HttpListener();
listener.Prefixes.Add(baseUrl);
listener.Start();

var items = new Dictionary<int, string> { [1] = "Keyboard", [2] = "Mouse" };
var serverTask = Task.Run(async () =>
{
    for (int i = 0; i < 2; i++)
    {
        var ctx = await listener.GetContextAsync();
        string path = ctx.Request.Url?.AbsolutePath ?? "/";
        byte[] body;
        if (path == "/api/items/1")
        {
            ctx.Response.StatusCode = 200;
            body = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new { Id = 1, Name = items[1] }));
        }
        else
        {
            ctx.Response.StatusCode = 404;
            body = Encoding.UTF8.GetBytes("{\"error\":\"Not Found\"}");
        }
        ctx.Response.ContentType = "application/json";
        await ctx.Response.OutputStream.WriteAsync(body);
        ctx.Response.Close();
    }
});

using var client = new HttpClient { BaseAddress = new Uri(baseUrl) };
var okResp = await client.GetAsync("api/items/1");
Console.WriteLine($"GET /api/items/1 -> {(int)okResp.StatusCode}: {await okResp.Content.ReadAsStringAsync()}");

var missingResp = await client.GetAsync("api/items/99");
Console.WriteLine($"GET /api/items/99 -> {(int)missingResp.StatusCode}: {await missingResp.Content.ReadAsStringAsync()}");

await serverTask;
listener.Stop();

static int GetFreePort()
{
    using var tcp = new TcpListener(IPAddress.Loopback, 0);
    tcp.Start();
    return ((IPEndPoint)tcp.LocalEndpoint).Port;
}
