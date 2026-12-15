string[] tags = { "csharp", "dotnet", "csharp", "linq", "dotnet", "async" };

var seen = new HashSet<string>();
var distinct = new List<string>();
foreach (string tag in tags)
{
    if (seen.Add(tag))
    {
        distinct.Add(tag);
    }
}

Console.WriteLine(string.Join(", ", distinct));
Console.WriteLine($"{tags.Length - distinct.Count} duplicates removed");
