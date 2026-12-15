int[] scores = { 72, 88, 65, 91, 80 };

Console.WriteLine($"Count: {scores.Length}");
Console.WriteLine($"First: {scores[0]}, last: {scores[^1]}");

int total = 0;
foreach (int score in scores)
{
    total += score;
}
Console.WriteLine($"Total: {total}, average: {(double)total / scores.Length:F1}");

Array.Sort(scores);
Console.WriteLine("Sorted: " + string.Join(", ", scores));
Array.Reverse(scores);
Console.WriteLine("Descending: " + string.Join(", ", scores));
Console.WriteLine($"Index of 80: {Array.IndexOf(scores, 80)}");
Console.WriteLine($"Index of 50: {Array.IndexOf(scores, 50)}");

int[] topThree = new int[3];
Array.Copy(scores, topThree, 3);
Console.WriteLine("Top three: " + string.Join(", ", topThree));
Console.WriteLine("Range [1..4]: " + string.Join(", ", scores[1..4]));

string[] names = new string[3];
int[] zeros = new int[4];
Console.WriteLine($"Default string element is null: {names[0] is null}");
Console.WriteLine("Default ints: " + string.Join(" ", zeros));

int[] alias = scores;
alias[0] = 100;
Console.WriteLine($"scores[0] after changing alias[0]: {scores[0]}");
