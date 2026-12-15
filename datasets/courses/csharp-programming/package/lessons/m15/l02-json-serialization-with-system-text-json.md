## Learning objectives

By the end of this lesson you will be able to:

- serialize and deserialize C# objects and records cleanly using `JsonSerializer.Serialize` and `JsonSerializer.Deserialize<T>`,
- configure `JsonSerializerOptions` (`PropertyNamingPolicy = JsonNamingPolicy.CamelCase`, `WriteIndented`, `PropertyNameCaseInsensitive`) and reuse the options instance,
- control JSON shape with `[JsonPropertyName]`, `[JsonIgnore]`, and `JsonStringEnumConverter` for human-readable enums.

## Modern .NET JSON: `System.Text.Json`

Since .NET Core 3.0, **`System.Text.Json`** is the built-in, high-performance, allocation-friendly JSON library included in the base runtime (no external NuGet package required).

By default, `JsonSerializer` emits compact JSON and matches C# PascalCase property names (`FirstName` -> `"FirstName"`). Web APIs and JavaScript frontends almost always expect **camelCase** (`"firstName"`), readable string enums (`"Pending"` instead of `1`), and indented formatting for configuration files.

Configure those rules once in a **`static readonly JsonSerializerOptions`** instance! Why reuse it? Each `JsonSerializerOptions` caches compiled property metadata internally — allocating `new JsonSerializerOptions(...)` inside every HTTP request or loop throws away that cache and hurts throughput.

## Null safety on `Deserialize<T>`

`JsonSerializer.Deserialize<T>(json, options)` returns **`T?`** because valid JSON input `"null"` deserializes to `null`. Always null-check the return value (or use `?? throw new InvalidDataException(...)`) instead of suppressing nullable warnings blindly with `!`.

## Real-world application and common mistakes

REST clients, microservice configuration loaders, local CLI state caches, and event-bus payloads serialize DTOs and immutable `record` models via `System.Text.Json`.

Common mistakes include:
- Creating `new JsonSerializerOptions` per call instead of caching a single shared instance.
- Expecting private fields without public getters/setters or constructor parameters to serialize by default (`JsonSerializer` serializes public properties unless `[JsonInclude]` is added).
- Forgetting `JsonStringEnumConverter`, causing APIs to emit magic integers (`0`, `1`) instead of enum names.

#### Example: JsonSerializer with CamelCase, enums, attributes and null-safe deserialize

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;

var options = new JsonSerializerOptions
{
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    PropertyNameCaseInsensitive = true,
    Converters = { new JsonStringEnumConverter() }
};

var job = new ExportJob(101, JobStatus.Completed, "secret-token-xyz", DateTime.SpecifyKind(new DateTime(2026, 3, 15, 9, 30, 0), DateTimeKind.Utc));
string json = JsonSerializer.Serialize(job, options);
Console.WriteLine(json);

var restored = JsonSerializer.Deserialize<ExportJob>(json, options)
    ?? throw new InvalidOperationException("Null JSON payload");
Console.WriteLine($"Restored #{restored.JobId} status={restored.Status} token={restored.InternalToken ?? "<ignored>"}");

public enum JobStatus { Queued, Running, Completed }

public sealed record ExportJob(
    [property: JsonPropertyName("id")] int JobId,
    JobStatus Status,
    [property: JsonIgnore] string? InternalToken,
    DateTime CreatedUtc);
```

Expected output:

```text
{
  "id": 101,
  "status": "Completed",
  "createdUtc": "2026-03-15T09:30:00Z"
}
Restored #101 status=Completed token=<ignored>
```

- `[property: JsonPropertyName("id")]` maps positional record property `JobId` to `"id"`, while `[property: JsonIgnore]` excludes `InternalToken` from serialized output.
- `JsonStringEnumConverter` serializes `JobStatus.Completed` as `"Completed"` rather than `2`.
