List<string> tasks = new() { "Write report", "Email client" };
tasks.Add("Book meeting room");
tasks.Insert(0, "Check calendar");

Console.WriteLine($"Count: {tasks.Count}");
for (int i = 0; i < tasks.Count; i++)
{
    Console.WriteLine($"{i + 1}. {tasks[i]}");
}

bool removed = tasks.Remove("Email client");
tasks.RemoveAt(0);
Console.WriteLine($"Removed 'Email client': {removed}");
Console.WriteLine($"Contains 'Write report': {tasks.Contains("Write report")}");
Console.WriteLine($"Index of 'Book meeting room': {tasks.IndexOf("Book meeting room")}");

tasks.AddRange(new[] { "Plan sprint", "Archive files" });
tasks.Sort(StringComparer.Ordinal);
Console.WriteLine("Sorted: " + string.Join(" | ", tasks));

List<int> readings = new() { 12, -3, 40, 0, 150, -8, 75 };
int removedCount = readings.RemoveAll(n => n < 0);
Console.WriteLine($"Removed {removedCount} negative readings: {string.Join(", ", readings)}");
Console.WriteLine($"First reading above 100: {readings.Find(n => n > 100)}");
Console.WriteLine($"Any zero reading: {readings.Exists(n => n == 0)}");
