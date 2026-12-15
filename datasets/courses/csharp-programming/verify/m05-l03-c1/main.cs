var courseA = new HashSet<string> { "ana", "ben", "chen", "dara" };
var courseB = new HashSet<string> { "chen", "dara", "eli" };

bool addedAgain = courseA.Add("ben");
Console.WriteLine($"Adding ben again: {addedAgain}, count: {courseA.Count}");
Console.WriteLine($"Is eli in course A? {courseA.Contains("eli")}");

var both = new HashSet<string>(courseA);
both.IntersectWith(courseB);
var either = new HashSet<string>(courseA);
either.UnionWith(courseB);
var onlyA = new HashSet<string>(courseA);
onlyA.ExceptWith(courseB);

Console.WriteLine($"In both courses: {Sorted(both)}");
Console.WriteLine($"In either course: {Sorted(either)}");
Console.WriteLine($"Only in course A: {Sorted(onlyA)}");
Console.WriteLine($"Courses overlap: {courseA.Overlaps(courseB)}");
Console.WriteLine($"'both' is a subset of B: {both.IsSubsetOf(courseB)}");

string[] visits = { "home", "shop", "home", "blog", "shop", "home" };
var distinctPages = new HashSet<string>(visits);
Console.WriteLine($"{visits.Length} visits, {distinctPages.Count} distinct pages");

static string Sorted(HashSet<string> set)
{
    var list = new List<string>(set);
    list.Sort(StringComparer.Ordinal);
    return string.Join(", ", list);
}
