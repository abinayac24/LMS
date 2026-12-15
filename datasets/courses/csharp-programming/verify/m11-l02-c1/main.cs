var repo = new Dictionary<int, User> { [1] = new("Asha", "Ash"), [2] = new("Bilal", null) };

foreach (int id in new[] { 1, 2, 99 })
{
    Console.WriteLine(FormatGreeting(repo.GetValueOrDefault(id)));
}

static string FormatGreeting(User? user)
{
    if (user is null) return "Guest";
    string label = user.Nickname ?? user.FullName;
    return $"Hello, {label} ({label.Length} chars)";
}

public record User(string FullName, string? Nickname);
