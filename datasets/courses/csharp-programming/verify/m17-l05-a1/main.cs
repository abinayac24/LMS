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
