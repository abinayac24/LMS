## Learning objectives

- Combine a dictionary and lists to model real data.
- Validate input before storing it and produce a sorted, aligned report.

Read the brief and requirements, write your program, then compare it with the reference solution.

## Assignment: Student Grade Book

A tutor records test grades for several students in any order. Write a program that stores the grades in a `Dictionary<string, List<int>>`, rejects invalid grades and prints a report with each student's grades and average, the best student and the students who scored below 50 at least once.

### Requirements

1. Write a method `AddGrade(Dictionary<string, List<int>> book, string student, int grade)` that creates the student's list on first use and appends the grade.
2. Reject grades outside 0-100 by printing `Rejected grade <g> for <student>` and storing nothing.
3. Record these grades in this order: Maya 78, Leo 45, Maya 92, Ines 88, Ines 105, Leo 67, Ines 95, Leo 58, Maya 85.
4. Print a header `Student`/`Grades`/`Average` and one line per student sorted by name (ordinal), with the grades comma-separated and the average with two decimals, right-aligned.
5. Print the student with the best average, the students with at least one grade below 50 (or `none`) and the total number of grades recorded.
6. Do not use LINQ; use loops, `List<T>` and `Dictionary` methods.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct dictionary-of-lists model with AddGrade creating lists on demand | 25 |
| Validation of grades with the required message | 15 |
| Report sorted by name with correct averages and alignment | 25 |
| Best student, below-50 list and total computed correctly | 20 |
| Code quality: names, small methods, no duplicated logic | 15 |

### Hints

- `TryGetValue(student, out List<int>? list)` tells you whether the student already has a list.
- Copy `book.Keys` into a `List<string>` and sort it with `StringComparer.Ordinal`.
- `{average,8:F2}` right-aligns a number in 8 characters with two decimals.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Grade book

```csharp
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
```

Expected output:

```text
Rejected grade 105 for Ines

Student Grades         Average
Ines    88,95            91.50
Leo     45,67,58         56.67
Maya    78,92,85         85.00

Best average: Ines (91.50)
Below 50 at least once: Leo
Total grades recorded: 8
```

- `AddGrade` validates first; the invalid 105 is reported immediately and never stored.
- `TryGetValue` returns the existing list, or `false` so the method creates and stores a new list. Because a list
  is a reference type, `list.Add(grade)` changes the list stored in the dictionary.
- Sorting a copy of the keys makes the report order predictable.
- Leo's average is 170 / 3 = 56.666..., printed as 56.67 by `F2`.
