## Learning objectives

- separate data access (`ITaskRepository`), REST request routing (`TaskRouter`), and automated AAA unit tests cleanly,
- return semantic HTTP status codes (`201 Created`, `200 OK`, `400 Bad Request`, `404 Not Found`) with JSON payloads,
- verify every endpoint and validation rule deterministically with self-checking assertions.

## Design notes and edge cases

Implement an in-process RESTful task service + test suite using pure .NET 8:
1. Define `TaskRecord(int Id, string Title, bool Done)` and `ITaskRepository` with `InMemoryTaskRepository`.
2. Build `TaskRouter` handling `POST /tasks` (rejecting blank titles with `400`), `GET /tasks`, `GET /tasks/{id}` (`404` when missing), and `PATCH /tasks/{id}/complete` (`200` on success, `404` on missing).
3. Write an automated test suite of at least 4 AAA tests verifying creation, completion, missing-ID 404, and blank-title 400 validation, printing `[PASS]` per test.

## Assignment: REST task router and AAA test suite

Implement `ITaskRepository`, a testable JSON `TaskRouter` returning semantic HTTP codes, and a passing AAA test suite.

### Requirements

1. Use constructor Dependency Injection (`TaskRouter(ITaskRepository repo)`).
2. Validate blank titles (`400 Bad Request`) and missing task IDs (`404 Not Found`).
3. Serialize responses cleanly with `System.Text.Json`.
4. Include at least 4 independent unit tests asserting HTTP status codes and payloads.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Repository interface & DI separation | 25 |
| REST routing & status codes (200/201/400/404) | 25 |
| JSON serialization & validation | 20 |
| Independent AAA test assertions | 20 |
| Clean output & zero warnings | 10 |

### Hints

- Keep `TaskRouter.Handle(method, path, bodyJson)` returning `ApiResponse(int StatusCode, string Json)` so tests invoke it directly without network overhead.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Testable REST task router & AAA test suite reference solution

```csharp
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
```

Expected output:

```text
[PASS] POST /tasks returns 201 and assigns sequential Id
[PASS] POST /tasks with blank title returns 400
[PASS] GET /tasks/999 returns 404 Not Found
[PASS] PATCH /tasks/1/complete marks task Done
All 4 API tests passed.
```

- `TaskRouter` decouples routing/validation from HTTP transport so each route runs cleanly in sub-millisecond unit tests.
- Immutable record update `_items[idx] with { Done = true }` keeps task state transitions explicit and bug-free.
