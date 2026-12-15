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
