Console.WriteLine("C# Extension Methods".Truncate(12));
Console.WriteLine($"Slug: {"  Hello, .NET 8!  ".ToSlug()}");

var t1 = new Ticket("Fix login");
var t2 = new Ticket("Add metrics");
Console.WriteLine($"#{t1.Id} {t1.Title}, #{t2.Id} {t2.Title}, Total={Ticket.CreatedCount}");

public class Ticket(string title)
{
    private static int _seq;
    public int Id { get; } = Interlocked.Increment(ref _seq);
    public string Title { get; } = title;
    public static int CreatedCount => _seq;
}

public static class StringExtensions
{
    public static string Truncate(this string s, int maxLen)
        => s.Length <= maxLen ? s : s[..maxLen] + "...";

    public static string ToSlug(this string s)
    {
        var chars = s.Trim().ToLowerInvariant()
            .Select(c => char.IsLetterOrDigit(c) ? c : '-')
            .ToArray();
        return string.Join('-', new string(chars).Split('-', StringSplitOptions.RemoveEmptyEntries));
    }
}
