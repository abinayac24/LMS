var grades = new Dictionary<string, List<int>>();

AddGrade(grades, "Maya", 78);
AddGrade(grades, "Leo", 45);
AddGrade(grades, "Maya", 92);
AddGrade(grades, "Ines", 88);
AddGrade(grades, "Ines", 105);
AddGrade(grades, "Leo", 67);
AddGrade(grades, "Ines", 95);
AddGrade(grades, "Leo", 58);
AddGrade(grades, "Maya", 85);

var names = new List<string>(grades.Keys);
names.Sort(StringComparer.Ordinal);

Console.WriteLine();
Console.WriteLine($"{"Student",-8}{"Grades",-14}{"Average",8}");

string best = "";
double bestAverage = -1;
int totalGrades = 0;
var needHelp = new List<string>();

foreach (string name in names)
{
    List<int> list = grades[name];
    int sum = 0;
    int lowest = int.MaxValue;
    foreach (int g in list)
    {
        sum += g;
        if (g < lowest) lowest = g;
    }
    double average = (double)sum / list.Count;
    totalGrades += list.Count;

    Console.WriteLine($"{name,-8}{string.Join(",", list),-14}{average,8:F2}");

    if (average > bestAverage)
    {
        bestAverage = average;
        best = name;
    }
    if (lowest < 50)
    {
        needHelp.Add(name);
    }
}

Console.WriteLine();
Console.WriteLine($"Best average: {best} ({bestAverage:F2})");
Console.WriteLine($"Below 50 at least once: {(needHelp.Count == 0 ? "none" : string.Join(", ", needHelp))}");
Console.WriteLine($"Total grades recorded: {totalGrades}");

static void AddGrade(Dictionary<string, List<int>> book, string student, int grade)
{
    if (grade < 0 || grade > 100)
    {
        Console.WriteLine($"Rejected grade {grade} for {student}");
        return;
    }
    if (!book.TryGetValue(student, out List<int>? list))
    {
        list = new List<int>();
        book[student] = list;
    }
    list.Add(grade);
}
