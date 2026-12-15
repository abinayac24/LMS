string text = "the cat and the dog and the bird";
var counts = new Dictionary<string, int>();

foreach (string word in text.Split(' '))
{
    if (counts.TryGetValue(word, out int current))
    {
        counts[word] = current + 1;
    }
    else
    {
        counts[word] = 1;
    }
}

Console.WriteLine($"Words: {text.Split(' ').Length}, distinct: {counts.Count}");

var keys = new List<string>(counts.Keys);
keys.Sort(StringComparer.Ordinal);
foreach (string key in keys)
{
    Console.WriteLine($"{key,-5} {counts[key]}");
}

Console.WriteLine($"Contains 'cat': {counts.ContainsKey("cat")}");
Console.WriteLine($"Contains 'Cat': {counts.ContainsKey("Cat")}");
