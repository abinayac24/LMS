## Learning objectives

- Build a complete console program that reads input and prints formatted output.
- Use string interpolation with alignment.

Read the brief and requirements, write your program, then compare it with the reference solution.

Alignment in interpolation: `{value,10}` right-aligns `value` in a field 10 characters wide, `{value,-10}`
left-aligns it. You will use this formatting throughout the course.

## Assignment: Personal Introduction Card

Write a console program that asks for a name, a city and a learning goal and prints them as a framed card. A training centre uses such cards on its welcome screen, so the frame must line up exactly.

### Requirements

1. Prompt for `Name: `, `City: ` and `Goal: ` with `Console.Write` and read each answer with `Console.ReadLine()`.
2. Treat a missing answer (null) as an empty string using `?? ""`.
3. Print an empty line after the prompts, then a border of 37 asterisks.
4. Print one line per field in the form `* Name:  Ada ... *`: the label left-aligned in 6 characters, one space, the value left-aligned in 26 characters, then ` *`.
5. Finish with the same 37-asterisk border.
6. Use string interpolation with alignment, not manually typed spaces.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Program compiles and runs without warnings or errors | 20 |
| Prompts and input reading as specified, null handled | 20 |
| Card layout exactly as specified (borders and alignment) | 30 |
| Uses interpolation with alignment instead of hard-coded padding | 15 |
| Readable code: meaningful names, comments where useful | 15 |

### Hints

- `new string('*', 37)` creates a string of 37 asterisks.
- `$"* {"Name:",-6} {name,-26} *"` produces one line of the card.
- Test with a long goal (up to 26 characters) to check that the right border stays aligned.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Introduction card

```csharp
// Reads three answers and prints them as a framed card.
Console.Write("Name: ");
string name = Console.ReadLine() ?? "";
Console.Write("City: ");
string city = Console.ReadLine() ?? "";
Console.Write("Goal: ");
string goal = Console.ReadLine() ?? "";

string border = new string('*', 37);

Console.WriteLine();
Console.WriteLine(border);
Console.WriteLine($"* {"Name:",-6} {name,-26} *");
Console.WriteLine($"* {"City:",-6} {city,-26} *");
Console.WriteLine($"* {"Goal:",-6} {goal,-26} *");
Console.WriteLine(border);
```

Input used for this run:

```text
Ada
London
Become a .NET developer
```

Expected output:

```text
Name: City: Goal:
*************************************
* Name:  Ada                        *
* City:  London                     *
* Goal:  Become a .NET developer    *
*************************************
```

- `?? ""` replaces a null answer with an empty string, so `name`, `city` and `goal` are plain `string`.
- Each card line is 2 + 6 + 1 + 26 + 2 = 37 characters, the same as the border.
- The first output line shows the three prompts together because the recorded input was not echoed.
