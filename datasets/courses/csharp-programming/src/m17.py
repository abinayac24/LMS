from h import C, L, M, Q, S, links

L1 = L("Entity Framework Core Fundamentals & Repository Pattern", 55, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how **Entity Framework Core (EF Core)** maps C# domain entities and LINQ queries to SQL via `DbContext` and `DbSet<T>`,
- differentiate deferred database queries (`IQueryable<T>`), change tracking, and `AsNoTracking()` read optimization,
- implement clean repository abstractions testable without a live database server.

## How EF Core bridges C# OOP and relational SQL

**EF Core** is Microsoft's modern Object-Relational Mapper (ORM). You define standard C# entity classes plus a **`DbContext`** subclass exposing `DbSet<Product>` and `DbSet<Order>` properties. When you write `await db.Products.Where(p => p.Price >= 20m).OrderBy(p => p.Name).ToListAsync(ct)`, EF Core translates the LINQ expression tree (`IQueryable<T>`) into parameterized SQL (preventing SQL injection automatically!) and materializes typed objects from the rows returned.

For read-only endpoints, chaining **`.AsNoTracking()`** skips snapshot change-tracking allocations and dramatically cuts memory usage and CPU overhead. When mutating entities, load them with tracking enabled, modify properties, and call `await db.SaveChangesAsync(ct)` to emit a single transactional `UPDATE`/`INSERT`.

## Runnable abstraction vs NuGet DbContext

Because `Microsoft.EntityFrameworkCore` lives in an external NuGet package, the EF Core `DbContext` snippet below is marked for reading alongside an ASP.NET/EF solution (`dotnet add package Microsoft.EntityFrameworkCore.Sqlite`), while the second example runs standalone to demonstrate a clean repository interface (`IProductRepository`) backed by an in-memory store with LINQ queries and optimistic concurrency checks.

## Real-world application and common mistakes

Production web APIs combine `DbContext` migrations (`dotnet ef migrations add`) with repository or service layers so business logic stays decoupled from database drivers.

Common mistakes include:
- Calling `.ToList()` BEFORE `.Where(...)`, downloading an entire SQL table into RAM before filtering! Keep `IQueryable<T>` unmaterialized until filtering, sorting, and `Skip/Take` pagination are applied.
- Causing **N+1 query explosions** inside loops when accessing lazy navigation properties instead of eager `.Include(o => o.Lines)` or direct DTO projections (`.Select(...)`).
""", code=[
    C("EF Core DbContext, AsNoTracking read and parameterized LINQ (reference snippet)", r"""
using Microsoft.EntityFrameworkCore;

public sealed class Product
{
    public int Id { get; set; }
    public string Sku { get; set; } = "";
    public decimal Price { get; set; }
}

public sealed class StoreDbContext(DbContextOptions<StoreDbContext> options) : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();
}

// Inside an endpoint / service:
// var affordable = await db.Products
//     .AsNoTracking()
//     .Where(p => p.Price <= 50m)
//     .OrderBy(p => p.Sku)
//     .ToListAsync(ct);
""", explain=r"""
- `AsNoTracking()` tells EF Core not to cache change-tracking snapshots for read-only DTO queries.
- `Where` and `OrderBy` execute inside SQL when evaluated via `ToListAsync(ct)` rather than in C# memory.
""", norun="Requires Microsoft.EntityFrameworkCore NuGet package"),
    C("Testable IProductRepository implementation using pure .NET 8", r"""
IProductRepository repo = new InMemoryProductRepository();
repo.Add(new ProductItem(1, "KB-01", 79m));
repo.Add(new ProductItem(2, "MS-02", 39m));
repo.Add(new ProductItem(3, "MN-03", 249m));

var under100 = repo.FindUnderPrice(100m);
Console.WriteLine("Under $100: " + string.Join(", ", under100.Select(p => $"{p.Sku}=${p.Price:F0}")));

public sealed record ProductItem(int Id, string Sku, decimal Price);

public interface IProductRepository
{
    void Add(ProductItem item);
    IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice);
}

public sealed class InMemoryProductRepository : IProductRepository
{
    private readonly List<ProductItem> _items = [];
    public void Add(ProductItem item) => _items.Add(item);
    public IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice) =>
        _items.Where(p => p.Price <= maxPrice).OrderBy(p => p.Price).ToList();
}
""", output=r"""
Under $100: MS-02=$39, KB-01=$79
""", explain=r"""
- Depending on `IProductRepository` lets service code and unit tests swap between an in-memory store and a real EF Core `StoreDbContext` effortlessly.
"""),
], links=links("efcore"))

L2 = L("ASP.NET Core Minimal APIs, REST Routing and Unit Testing", 55, r"""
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
""", code=[
    C("ASP.NET Core Minimal API and xUnit pattern (reference snippet)", r"""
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
""", explain=r"""
- Typed `Results.Ok`, `Results.Created`, and `Results.NotFound` communicate exact HTTP status semantics to API consumers.
""", norun="Requires Microsoft.AspNetCore.App SDK (create with dotnet new webapi)"),
    C("Runnable HTTP REST Server (HttpListener) + HttpClient integration check", r"""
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
""", output=r"""
GET /api/items/1 -> 200: {"Id":1,"Name":"Keyboard"}
GET /api/items/99 -> 404: {"error":"Not Found"}
""", explain=r"""
- Binding port `0` via `TcpListener` avoids port collisions, letting `HttpListener` and `HttpClient` execute a real loopback REST round-trip (`200` JSON hit and `404` miss).
"""),
], links=links("aspnetcore", "testing"))

PRACTICE = L("Practice: Deterministic AAA Unit Tests & Time Abstraction", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- inject .NET 8's `TimeProvider` abstraction so expiration and scheduling logic becomes 100% deterministic in tests,
- build an Arrange-Act-Assert unit test suite verifying happy paths, boundary cases, and expected exceptions,
- separate pure business rules from transport/database code so tests run in milliseconds.

## Guided exercises

1. **Pure unit test runner (`AssertEqual` & `AssertThrows<T>`)**: Test a `CouponService` across active percentage discounts (`SAVE20` reducing `100m` to `80m`), expired timestamps throwing `InvalidOperationException`, and negative purchase totals rejecting inputs via `ArgumentOutOfRangeException`. Writing thin local assertion helpers lets you practice Arrange-Act-Assert discipline anywhere in plain .NET 8 before scaling up to xUnit or NUnit test projects.
2. **Deterministic clock via `TimeProvider`**: Inject .NET 8's built-in `TimeProvider` abstract base class (backed by a lightweight `FixedClock` subclass in tests) into `CouponService` instead of calling `DateTimeOffset.UtcNow` directly. Now expiry checks execute instantaneously and deterministically across timezones without `Task.Delay` or flaky CI clock skew.
3. **Clear failure diagnostics**: Always report both expected and actual values inside assertion failure messages so regressions pinpoint broken invariants immediately.

## Real-world application and common mistakes

Calling `DateTime.UtcNow` directly inside business services forces developers to sprinkle brittle `Thread.Sleep` waits or ugly conditional `#if TEST` hacks into production code! Injecting `TimeProvider` (using `TimeProvider.System` in production DI registration and a fake clock in tests) keeps scheduling, rate-limiter, token-expiry, and subscription-billing tests sub-millisecond and rock-solid. Always validate that tests also cover invalid boundaries rather than only happy paths, and keep test cases independent so failures never cascade between assertions.
""", code=[
    C("AAA unit tests with FakeTimeProvider and exception assertions", r"""
var tests = new List<(string Name, Action Run)>
{
    ("Valid coupon succeeds before expiry", () =>
    {
        var clock = new FixedClock(new DateTimeOffset(2026, 6, 1, 12, 0, 0, TimeSpan.Zero));
        var service = new CouponService(clock);
        var expires = new DateTimeOffset(2026, 6, 10, 0, 0, 0, TimeSpan.Zero);
        AssertEqual(80m, service.Apply("SAVE20", 100m, 0.20m, expires));
    }),
    ("Expired coupon throws InvalidOperationException", () =>
    {
        var clock = new FixedClock(new DateTimeOffset(2026, 6, 15, 0, 0, 0, TimeSpan.Zero));
        var service = new CouponService(clock);
        var expires = new DateTimeOffset(2026, 6, 10, 0, 0, 0, TimeSpan.Zero);
        AssertThrows<InvalidOperationException>(() => service.Apply("SAVE20", 100m, 0.20m, expires));
    }),
    ("Negative price throws ArgumentOutOfRangeException", () =>
    {
        var clock = new FixedClock(DateTimeOffset.UnixEpoch);
        var service = new CouponService(clock);
        AssertThrows<ArgumentOutOfRangeException>(() => service.Apply("X", -5m, 0.10m, DateTimeOffset.MaxValue));
    }),
};

int passed = 0;
foreach (var (name, run) in tests)
{
    run();
    passed++;
    Console.WriteLine($"[PASS] {name}");
}
Console.WriteLine($"Tests passed: {passed}/{tests.Count}");

static void AssertEqual<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual))
        throw new Exception($"Expected {expected}, got {actual}");
}

static void AssertThrows<TEx>(Action act) where TEx : Exception
{
    try { act(); }
    catch (TEx) { return; }
    throw new Exception($"Expected {typeof(TEx).Name} to be thrown");
}

public sealed class FixedClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

public sealed class CouponService(TimeProvider clock)
{
    public decimal Apply(string code, decimal amount, decimal rate, DateTimeOffset expiresUtc)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(code);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(amount);
        if (clock.GetUtcNow() > expiresUtc)
            throw new InvalidOperationException("Coupon expired.");
        return Math.Round(amount * (1m - rate), 2);
    }
}
""", output=r"""
[PASS] Valid coupon succeeds before expiry
[PASS] Expired coupon throws InvalidOperationException
[PASS] Negative price throws ArgumentOutOfRangeException
Tests passed: 3/3
""", explain=r"""
- Subclassing .NET 8's built-in `TimeProvider` gives tests full control over `GetUtcNow()` without external mocking libraries or flaky `Thread.Sleep` calls.
"""),
], links=links("testing"))

QUIZ = L("Module 17 Assessment: EF Core, Minimal APIs & Unit Testing", 25, r"""
## Learning objectives

Verify your understanding of EF Core tracking/projections, DI service lifetimes, REST status semantics, and deterministic AAA unit tests.

## Instructions

Answer each question carefully from memory before checking the detailed Answer Key explanations below. Pay particular attention to four high-impact areas tested regularly in .NET backend interviews and production code reviews:

1. Avoiding unnecessary EF Core change-tracking allocations with `AsNoTracking()` on read queries and preventing N+1 loops with projections or eager includes.
2. Enforcing safe ASP.NET Core Dependency Injection lifetimes so a short-lived `Scoped` `DbContext` is never trapped inside a process-wide `Singleton`.
3. Returning explicit semantic HTTP status codes (`200`, `201 Created`, `400 BadRequest`, `404 NotFound`) from Minimal API endpoints.
4. Decoupling domain clocks with `TimeProvider` so unit tests stay deterministic.
""", quiz=[
    Q("mcq", "Which EF Core LINQ method reduces memory allocation on read-only queries by skipping change-tracker snapshots?", 1,
      "`AsNoTracking()` disables entity snapshot tracking for queries that only project or read rows.",
      options=["Include()", "AsNoTracking()", "SaveChanges()", "FromSqlRaw()"]),
    Q("truefalse", "Injecting a `Scoped` EF Core `DbContext` directly into a `Singleton` service is safe and recommended in ASP.NET Core.", False,
      "That causes a captive dependency bug: the `DbContext` stays alive across requests (not thread-safe!) and ASP.NET Core's scope validation throws on startup."),
    Q("short", "What causes an N+1 query problem in an ORM like EF Core, and how do you eliminate it?",
      "Looping over parent rows and issuing one extra database query per child collection; fix it using eager `.Include(...)` or a single `.Select(...)` DTO projection.",
      "Always inspect generated SQL queries in development logs."),
    Q("mcq", "In ASP.NET Core Minimal APIs, which helper returns HTTP 201 with a `Location` header pointing to the newly created resource?", 2,
      "`Results.Created(uri, value)` emits status `201 Created` along with the `Location` header and JSON body.",
      options=["Results.Ok(value)", "Results.NoContent()", "Results.Created(uri, value)", "Results.Accepted()"]),
    Q("short", "Why does .NET 8 provide `TimeProvider` for unit-testing time-dependent code?",
      "Tests can inject a fake clock returning fixed timestamps instead of relying on `DateTime.UtcNow`, preventing flaky timing failures.",
      "`TimeProvider` is built directly into `System` starting in .NET 8."),
])

ASSIGN = L("Assignment: Minimal Task Service, REST Router & Test Suite", 55, r"""
## Learning objectives

- separate data access (`ITaskRepository`), REST request routing (`TaskRouter`), and automated AAA unit tests cleanly,
- return semantic HTTP status codes (`201 Created`, `200 OK`, `400 Bad Request`, `404 Not Found`) with JSON payloads,
- verify every endpoint and validation rule deterministically with self-checking assertions.

## Design notes and edge cases

Implement an in-process RESTful task service + test suite using pure .NET 8:
1. Define `TaskRecord(int Id, string Title, bool Done)` and `ITaskRepository` with `InMemoryTaskRepository`.
2. Build `TaskRouter` handling `POST /tasks` (rejecting blank titles with `400`), `GET /tasks`, `GET /tasks/{id}` (`404` when missing), and `PATCH /tasks/{id}/complete` (`200` on success, `404` on missing).
3. Write an automated test suite of at least 4 AAA tests verifying creation, completion, missing-ID 404, and blank-title 400 validation, printing `[PASS]` per test.
""", assignment={
    "title": "REST task router and AAA test suite",
    "brief": "Implement `ITaskRepository`, a testable JSON `TaskRouter` returning semantic HTTP codes, and a passing AAA test suite.",
    "requirements": [
        "Use constructor Dependency Injection (`TaskRouter(ITaskRepository repo)`).",
        "Validate blank titles (`400 Bad Request`) and missing task IDs (`404 Not Found`).",
        "Serialize responses cleanly with `System.Text.Json`.",
        "Include at least 4 independent unit tests asserting HTTP status codes and payloads.",
    ],
    "rubric": [("Repository interface & DI separation", 25), ("REST routing & status codes (200/201/400/404)", 25),
               ("JSON serialization & validation", 20), ("Independent AAA test assertions", 20),
               ("Clean output & zero warnings", 10)],
    "hints": ["Keep `TaskRouter.Handle(method, path, bodyJson)` returning `ApiResponse(int StatusCode, string Json)` so tests invoke it directly without network overhead."],
    "solution": C("Testable REST task router & AAA test suite reference solution", r"""
using System.Text.Json;

var tests = new List<(string Name, Action Run)>
{
    ("POST /tasks returns 201 and assigns sequential Id", () =>
    {
        var router = new TaskRouter(new InMemoryTaskRepository());
        var res = router.Handle("POST", "/tasks", "{\"title\":\"Write EF tests\"}");
        AssertEq(201, res.StatusCode);
        var created = JsonSerializer.Deserialize<TaskRecord>(res.Json)!;
        AssertEq(1, created.Id);
        AssertEq(false, created.Done);
    }),
    ("POST /tasks with blank title returns 400", () =>
    {
        var router = new TaskRouter(new InMemoryTaskRepository());
        var res = router.Handle("POST", "/tasks", "{\"title\":\"   \"}");
        AssertEq(400, res.StatusCode);
    }),
    ("GET /tasks/999 returns 404 Not Found", () =>
    {
        var router = new TaskRouter(new InMemoryTaskRepository());
        var res = router.Handle("GET", "/tasks/999");
        AssertEq(404, res.StatusCode);
    }),
    ("PATCH /tasks/1/complete marks task Done", () =>
    {
        var router = new TaskRouter(new InMemoryTaskRepository());
        router.Handle("POST", "/tasks", "{\"title\":\"Ship API\"}");
        var res = router.Handle("PATCH", "/tasks/1/complete");
        AssertEq(200, res.StatusCode);
        var updated = JsonSerializer.Deserialize<TaskRecord>(res.Json)!;
        AssertEq(true, updated.Done);
    }),
};

foreach (var (name, run) in tests)
{
    run();
    Console.WriteLine($"[PASS] {name}");
}
Console.WriteLine($"All {tests.Count} API tests passed.");

static void AssertEq<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual))
        throw new Exception($"Expected {expected}, got {actual}");
}

public sealed record TaskRecord(int Id, string Title, bool Done);
public sealed record CreateTaskInput(string? Title);
public sealed record ApiResponse(int StatusCode, string Json);

public interface ITaskRepository
{
    TaskRecord Add(string title);
    IReadOnlyList<TaskRecord> All();
    TaskRecord? Get(int id);
    TaskRecord? Complete(int id);
}

public sealed class InMemoryTaskRepository : ITaskRepository
{
    private readonly List<TaskRecord> _items = [];
    private int _nextId = 1;

    public TaskRecord Add(string title)
    {
        var item = new TaskRecord(_nextId++, title.Trim(), false);
        _items.Add(item);
        return item;
    }

    public IReadOnlyList<TaskRecord> All() => _items.AsReadOnly();
    public TaskRecord? Get(int id) => _items.FirstOrDefault(x => x.Id == id);

    public TaskRecord? Complete(int id)
    {
        int idx = _items.FindIndex(x => x.Id == id);
        if (idx < 0) return null;
        _items[idx] = _items[idx] with { Done = true };
        return _items[idx];
    }
}

public sealed class TaskRouter(ITaskRepository repo)
{
    private static readonly JsonSerializerOptions Opts = new() { PropertyNameCaseInsensitive = true };

    public ApiResponse Handle(string method, string path, string? bodyJson = null)
    {
        if (method == "GET" && path == "/tasks")
            return Ok(200, repo.All());

        if (method == "POST" && path == "/tasks")
        {
            var input = string.IsNullOrWhiteSpace(bodyJson)
                ? null
                : JsonSerializer.Deserialize<CreateTaskInput>(bodyJson, Opts);
            if (input is null || string.IsNullOrWhiteSpace(input.Title))
                return Ok(400, new { error = "Title is required." });
            return Ok(201, repo.Add(input.Title));
        }

        if (method == "GET" && path.StartsWith("/tasks/") && int.TryParse(path[7..], out int getId))
            return repo.Get(getId) is { } found ? Ok(200, found) : Ok(404, new { error = "Not found." });

        if (method == "PATCH" && path.StartsWith("/tasks/") && path.EndsWith("/complete") &&
            int.TryParse(path[7..^9], out int patchId))
            return repo.Complete(patchId) is { } done ? Ok(200, done) : Ok(404, new { error = "Not found." });

        return Ok(404, new { error = "Unknown route." });
    }

    private static ApiResponse Ok(int code, object payload) =>
        new(code, JsonSerializer.Serialize(payload));
}
""", output=r"""
[PASS] POST /tasks returns 201 and assigns sequential Id
[PASS] POST /tasks with blank title returns 400
[PASS] GET /tasks/999 returns 404 Not Found
[PASS] PATCH /tasks/1/complete marks task Done
All 4 API tests passed.
""", explain=r"""
- `TaskRouter` decouples routing/validation from HTTP transport so each route runs cleanly in sub-millisecond unit tests.
- Immutable record update `_items[idx] with { Done = true }` keeps task state transitions explicit and bug-free.
"""),
})

MODULE = M("Entity Framework Core, ASP.NET Core Minimal APIs & Testing", "EF Core DbContext, AsNoTracking, REST Minimal APIs, Dependency Injection lifetimes and AAA testing.", [
    S("Concepts", "EF Core, Minimal APIs, DI lifetimes and REST routing.", [L1, L2]),
    S("Practice", "Deterministic TimeProvider tests and assertion helpers.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 17.", [QUIZ, ASSIGN]),
])
