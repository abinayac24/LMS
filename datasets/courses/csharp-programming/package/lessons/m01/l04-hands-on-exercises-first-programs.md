## Learning objectives

- Practise creating, editing and running console projects.
- Use `Console.Write`, `Console.WriteLine`, `Console.ReadLine` and command-line arguments.
- Find and fix typical beginner errors.

Create a new project for each exercise (`dotnet new console -o Ex1` ...) or reuse one project and replace
`Program.cs` each time. Try each exercise before you read its solution.

## Exercise 1 (beginner): a banner

Print the banner below exactly, using one `Console.WriteLine` per line.

```text
+----------------------+
|  Learning C# today!  |
+----------------------+
```

*Hint:* count the characters: the middle line must be as wide as the borders (24 characters).

## Exercise 2 (beginner): arithmetic in output

Print the results of `7 + 5`, `7 - 5`, `7 * 5` and `7 / 5` on separate lines in the form `7 + 5 = 12`. Observe
the last one: what does `7 / 5` print, and why? (Integer division is explained in module 2.)

## Exercise 3 (intermediate): a greeting from input

Ask for a first name and a favourite programming language, then print
`Hello <name>! Good luck with <language>.` See the solution for the exact prompts.

## Exercise 4 (advanced): arguments

Write a program that prints how many command-line arguments it received and then each argument on its own line,
numbered from 1, for example `1: red`. Run it with `dotnet run -- red green blue`. If there are no arguments, print
`No arguments given.` instead (use `if (args.Length == 0)`; conditionals come in module 3, but this one is simple).

## Exercise 5 (debugging): fix the program

The following program does not compile. Find **three** errors before reading the explanation.

```csharp
console.WriteLine("Start")
Console.WriteLine("Total: " + 10);
Console.Writeline("End");
```

## Exercise 6 (real-world scenario): a café receipt header

A small café wants its till program to print a header for every receipt. Print:

```text
==============================
        CORNER CAFE
   12 Market Street, Leeds
==============================
Receipt no. 1042
```

The receipt number comes from the first command-line argument.

#### Example: Solution 1: banner

```csharp
Console.WriteLine("+----------------------+");
Console.WriteLine("|  Learning C# today!  |");
Console.WriteLine("+----------------------+");
```

Expected output:

```text
+----------------------+
|  Learning C# today!  |
+----------------------+
```

Each line is a separate string literal; the text inside the quotes is printed exactly as written.

#### Example: Solution 2: arithmetic in output

```csharp
Console.WriteLine("7 + 5 = " + (7 + 5));
Console.WriteLine("7 - 5 = " + (7 - 5));
Console.WriteLine("7 * 5 = " + (7 * 5));
Console.WriteLine("7 / 5 = " + (7 / 5));
Console.WriteLine("7 / 5.0 = " + (7 / 5.0));
```

Expected output:

```text
7 + 5 = 12
7 - 5 = 2
7 * 5 = 35
7 / 5 = 1
7 / 5.0 = 1.4
```

- The parentheses matter: without them `"7 + 5 = " + 7 + 5` would join the text with `7` and then `5`,
  printing `7 + 5 = 75`.
- `7 / 5` divides two integers, so the fractional part is discarded and the result is `1`.
- `7 / 5.0` involves a `double`, so the result is `1.4`.

#### Example: Solution 3: greeting from input

```csharp
Console.Write("First name: ");
string? name = Console.ReadLine();
Console.Write("Favourite language: ");
string? language = Console.ReadLine();
Console.WriteLine();
Console.WriteLine($"Hello {name}! Good luck with {language}.");
```

Input used for this run:

```text
Linus
C#
```

Expected output:

```text
First name: Favourite language:
Hello Linus! Good luck with C#.
```

As in the lesson example, the redirected input is not echoed, so both prompts appear on one line; at the keyboard you will see what you type.

#### Example: Solution 4: listing arguments

```csharp
if (args.Length == 0)
{
    Console.WriteLine("No arguments given.");
}
else
{
    Console.WriteLine($"Received {args.Length} argument(s):");
    for (int i = 0; i < args.Length; i++)
    {
        Console.WriteLine($"{i + 1}: {args[i]}");
    }
}
```

Expected output:

```text
Received 3 argument(s):
1: red
2: green
3: blue
```

- Top-level statements can use `args` directly.
- Array indexes start at 0, so the program prints `i + 1` to number from 1.

#### Example: Solution 5: the corrected program

```csharp
Console.WriteLine("Start");
Console.WriteLine("Total: " + 10);
Console.WriteLine("End");
```

Expected output:

```text
Start
Total: 10
End
```

The three errors were: `console` must be `Console` (CS0103: the name does not exist), the first statement had
no semicolon (CS1002), and `Writeline` must be `WriteLine` (CS0117: 'Console' does not contain a definition for
'Writeline'). All three come from C#'s case-sensitivity and its statement terminator.

#### Example: Solution 6: café receipt header

```csharp
string receiptNumber = args.Length > 0 ? args[0] : "0000";

Console.WriteLine("==============================");
Console.WriteLine("        CORNER CAFE");
Console.WriteLine("   12 Market Street, Leeds");
Console.WriteLine("==============================");
Console.WriteLine($"Receipt no. {receiptNumber}");
```

Expected output:

```text
==============================
        CORNER CAFE
   12 Market Street, Leeds
==============================
Receipt no. 1042
```

- `args.Length > 0 ? args[0] : "0000"` uses the conditional operator (module 2): take the first argument if
  there is one, otherwise a default, so the program never fails when started without arguments.
- The rest is plain output; in a real till system the shop details would come from configuration.
