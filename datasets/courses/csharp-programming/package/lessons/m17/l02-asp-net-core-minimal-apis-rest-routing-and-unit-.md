## Learning objectives

By the end of this lesson you will be able to:

- design clean REST endpoints in **ASP.NET Core Minimal APIs** (`MapGet`, `MapPost`, typed `Results.Ok`/`Results.Created`/`Results.NotFound`),
- register services via **Dependency Injection** (`AddScoped`, `AddSingleton`, `AddTransient`) and bind JSON payloads automatically,
- write automated unit tests following the **Arrange-Act-Assert (AAA)** pattern (`Fact` / `[Theory]` in xUnit) to verify edge cases deterministically.

## Minimal APIs and Dependency Injection lifetimes

ASP.NET Core Minimal APIs let you build fast HTTP services in a few readable lines: `var builder = WebApplication.CreateBuilder(args);` registers dependencies on `builder.Services`, and `app.MapGet("/api/items/{id:int}", ...)` maps routes directly with OpenAPI metadata and automatic `System.Text.Json` serialization.

Understanding DI service lifetimes prevents subtle bugs:
- **`Singleton`**: one instance shared across the whole process (must be thread-safe; never inject a `Scoped` `DbContext` into a `Singleton`!).
- **`Scoped`**: one fresh instance per HTTP request (standard for EF Core `DbContext` and business services).
- **`Transient`**: brand-new instance every time it is requested (lightweight stateless helpers).

## Automated unit testing with AAA and xUnit

Unit tests verify small pieces of behavior quickly without touching databases or live networks. Each test uses **Arrange** (set up inputs/fakes), **Act** (call the method), and **Assert** (verify return values, state, or expected exceptions via `Assert.Equal`, `Assert.Throws<ArgumentException>`).

## Real-world application and common mistakes

Backend teams expose REST APIs with ASP.NET Core Minimal APIs and run xUnit + `WebApplicationFactory` integration tests on every pull request in CI.

Common mistakes include:
- Injecting a `Scoped` repository/`DbContext` into a `Singleton` background cache ("captive dependency" crash at runtime).
- Returning `200 OK` with `null` instead of semantic HTTP status codes (`404 NotFound`, `400 BadRequest`, `201 Created`).
- Writing tests that depend on `DateTime.Now` or shared mutable static state, causing flaky CI failures.

#### Example: ASP.NET Core Minimal API and xUnit pattern (reference snippet)

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

// Program.cs (ASP.NET Core Web SDK):
// var builder = WebApplication.CreateBuilder(args);
// builder.Services.AddSingleton<TaskStore>();
// var app = builder.Build();
// app.MapGet("/tasks/{id:int}", (int id, TaskStore store) =>
//     store.Find(id) is { } t ? Results.Ok(t) : Results.NotFound());
// app.MapPost("/tasks", (TaskInput input, TaskStore store) =>
// {
//     var created = store.Create(input.Title);
//     return Results.Created($"/tasks/{created.Id}", created);
// });
// app.Run();
```

Expected output:

```text
@@
```

- Typed `Results.Ok`, `Results.Created`, and `Results.NotFound` communicate exact HTTP status semantics to API consumers.

#### Example: Runnable HTTP REST Server (HttpListener) + HttpClient integration check

```csharp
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
```

Expected output:

```text
GET /api/items/1 -> 200: {"Id":1,"Name":"Keyboard"}
GET /api/items/99 -> 404: {"error":"Not Found"}
```

- Binding port `0` via `TcpListener` avoids port collisions, letting `HttpListener` and `HttpClient` execute a real loopback REST round-trip (`200` JSON hit and `404` miss).
