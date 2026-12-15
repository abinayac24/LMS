from h import C, L, M, Q, S, links

L1 = L("Conditionals: if, switch Statements and switch Expressions", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write clear `if / else if / else` chains with mandatory boolean conditions (C# forbids `if (1)`),
- use traditional `switch` statements (remembering C# forbids implicit fall-through between non-empty cases),
- write concise modern C# **switch expressions** (`=>`) with relational and discard (`_`) arms.

## Boolean conditions and `switch` safety

Unlike C or C++, C# requires the condition inside `if (...)` to be strictly of type `bool` — writing `if (count)` where `count` is an `int` fails to compile immediately, preventing accidental `=` vs `==` typos.

In a traditional C# `switch` statement, every non-empty `case` block **must end** with `break`, `return`, or `throw`. C# completely forbids accidental fall-through from one case into the next!

## Modern C# `switch` expressions

When mapping an input to a value, a `switch` expression is shorter, safer (the compiler warns if you miss a case!), and guarantees a value on every branch:

```csharp
string label = score switch
{
    >= 90 => "A",
    >= 80 => "B",
    >= 70 => "C",
    >= 60 => "D",
    _     => "F"
};
```

The `_` discard arm acts like `default` and matches anything not caught above.

## Real-world application and common mistakes

Shipping-tier calculators, HTTP status mappers, feature-flag routers, and validation state transitions read far more cleanly as `switch` expressions than deeply nested `if/else` ladders. Because the C# compiler checks exhaustiveness when switching over booleans, enums, or tuples, omitting an unhandled case immediately raises a compiler warning before broken code ever reaches staging.

Common mistakes to avoid:
- Ordering overlapping relational arms incorrectly — placing `>= 60` before `>= 90` prevents `>= 90` from ever matching, which C# immediately rejects as an unreachable pattern error! Always write stricter bounds first.
- Trying to write truthy integer checks like `if (items.Count)` or `if (ptr)` from C/C++/JavaScript; in C# every branching condition must evaluate explicitly to `bool`.
- Leaving out `break;` in non-empty `switch` statement cases or mutating the same switch scrutinee inside an unguarded `when` filter without documenting why order matters.
""", code=[
    C("if/else, switch statement and relational switch expression", r"""
int[] scores = [95, 82, 74, 58];
foreach (int s in scores)
{
    string grade = s switch
    {
        >= 90 => "A",
        >= 80 => "B",
        >= 70 => "C",
        >= 60 => "D",
        _ => "F"
    };
    string status = s >= 60 ? "Pass" : "Retake";
    Console.WriteLine($"{s} -> {grade} ({status})");
}

string role = "editor";
switch (role)
{
    case "admin":
    case "editor":
        Console.WriteLine("Write access granted");
        break;
    default:
        Console.WriteLine("Read-only access");
        break;
}
""", output=r"""
95 -> A (Pass)
82 -> B (Pass)
74 -> C (Pass)
58 -> F (Retake)
Write access granted
""", explain=r"""
- Empty stacked cases (`case "admin": case "editor":`) share one handler cleanly; non-empty cases require `break`.
- Relational patterns (`>= 90`) inside `switch` expressions must list stricter conditions before broader ones.
"""),
], links=links("ifelse", "switchexpr"))

L2 = L("Loops: for, while, do-while, foreach, break and continue", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose cleanly among `for`, `foreach`, `while`, and `do-while` loops,
- iterate over collections safely with `foreach` without off-by-one index bugs,
- control loop flow with `break`, `continue`, and nested loop patterns.

## Choosing the right C# loop

| Loop | Best for | Condition checked |
|---|---|---|
| `foreach (var x in items)` | Reading every element of arrays, lists, strings | Before each element |
| `for (int i = 0; i < n; i++)` | Counting or needing the element index `i` | Before each iteration |
| `while (cond)` | Repeating until an external condition changes | Before each iteration |
| `do { ... } while (cond);` | Menus/prompts that must run at least once | After each iteration |

Notice a key safety guarantee in `foreach`: the loop variable is read-only and you cannot mutate the collection size (add/remove items from a `List<T>`) while `foreach` is enumerating it — doing so throws `InvalidOperationException`.

## Controlling loops with `break`, `continue`, and nested loops

Inside any loop, **`continue`** skips the remainder of the current iteration and advances immediately to the next check or step, while **`break`** exits the innermost enclosing loop immediately once a target item is found. In nested loops, `break` only exits the inner loop — if you need to break out of multiple loop levels at once, extract the search into a helper method and use `return` cleanly instead of setting fragile boolean exit flags.

## Real-world application and common mistakes

Log scanners, interactive command-line menu prompts, retry backoffs, and Euclidean GCD computations rely on `while` and `do-while` loops, whereas collection traversals iterate cleanly with `foreach` (which also underpins LINQ in Module 14). Watch carefully for three classic loop bugs:
- Placing an accidental trailing semicolon right after `for (int i = 0; i < 5; i++);` or `while (cond);`, creating an unintended empty loop body.
- Forgetting to update the condition variable inside a `while` loop, resulting in an infinite hang.
- Adding or removing elements inside `foreach` instead of indexing backwards with `for` or calling `list.RemoveAll(...)`.
""", code=[
    C("for, foreach, while GCD and break/continue", r"""
// Sum odd numbers below 10 using continue
int oddSum = 0;
for (int i = 1; i < 10; i++)
{
    if (i % 2 == 0) continue;
    oddSum += i;
}
Console.WriteLine($"Odd sum 1..9: {oddSum}");

// Euclid GCD with while
int a = 84, b = 36;
while (b != 0)
{
    (a, b) = (b, a % b);
}
Console.WriteLine($"GCD(84, 36) = {a}");

// Search with foreach and break
string[] tags = ["beta", "sql", "dotnet", "cloud"];
foreach (string t in tags)
{
    if (t.StartsWith("dot"))
    {
        Console.WriteLine($"Found tag: {t}");
        break;
    }
}
""", output=r"""
Odd sum 1..9: 25
GCD(84, 36) = 12
Found tag: dotnet
""", explain=r"""
- Tuple swap `(a, b) = (b, a % b)` updates both variables concurrently without a temporary variable.
- `continue` skips even numbers; `break` exits `foreach` as soon as `"dotnet"` is found.
"""),
], links=links("loops"))

PRACTICE = L("Practice: Control Flow Exercises", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- implement classic branching and loop algorithms (`FizzBuzz`, prime testing, tiered fees),
- replace verbose `if/else` ladders with clean C# `switch` expressions,
- diagnose stray loop semicolons and off-by-one bounds bugs.

## Exercise 1 (beginner): Tiered shipping calculator

Compute shipping fee using a `switch` expression on package weight (`<= 1 kg` -> `5.00m`, `<= 5 kg` -> `12.00m`, `<= 20 kg` -> `25.00m`, else `40.00m`).

## Exercise 2 (intermediate): Prime numbers under 30

Use nested `for` loops testing divisors up to `d * d <= n` to collect all primes below 30.

## Exercise 3 (intermediate): FizzBuzz 1..15

Print numbers `1..15`, replacing multiples of 3 with `"Fizz"`, 5 with `"Buzz"`, and both with `"FizzBuzz"`.

## Exercise 4 (debugging): Stray semicolon after while/for

```csharp
int i = 0;
while (i < 3) ;
{
    Console.WriteLine(i);
    i++;
}
```

The semicolon after `while (i < 3)` acts as an empty infinite loop body! Remove the `;` so the `{ ... }` block is the loop body.

## Exercise 5 (advanced): Real-world scenario, tiered electricity bill

Charge `0.12m` for the first 100 kWh, `0.16m` for the next 200 kWh, and `0.22m` above 300 kWh across sample households. Split consumption strictly into capped slab increments (`Math.Min(kwh, 100)`, `Math.Max(0, Math.Min(kwh - 100, 200))`, and `Math.Max(0, kwh - 300)`) so negative bracket counts never slip in and progressive billing brackets stay transparent.

## Walkthrough & verification tips

Before clicking run, trace each sample manually:
- For `ShippingFee(3.2)`, verify `<= 1.0` fails and `<= 5.0` matches first, returning `12.00`.
- For primes under 30, trace why starting `d` at `2` and stopping at `d * d <= n` excludes `1` while cutting divisor checks from $O(n)$ down to $O(\sqrt{n})$.
- Notice in FizzBuzz that matching tuple patterns `(true, true)`, `(true, false)`, and `(false, true)` guarantees exact precedence regardless of how later clauses are ordered, keeping every branch clear and self-documenting.
""", code=[
    C("Solutions 1, 2, 3 & 5: shipping switch, primes, FizzBuzz and tariff", r"""
decimal ShippingFee(double kg) => kg switch
{
    <= 1.0 => 5.00m,
    <= 5.0 => 12.00m,
    <= 20.0 => 25.00m,
    _ => 40.00m
};
Console.WriteLine($"Shipping 3.2kg: {ShippingFee(3.2):F2}, 25kg: {ShippingFee(25):F2}");

var primes = new List<int>();
for (int n = 2; n < 30; n++)
{
    bool prime = true;
    for (int d = 2; d * d <= n; d++)
    {
        if (n % d == 0) { prime = false; break; }
    }
    if (prime) primes.Add(n);
}
Console.WriteLine("Primes < 30: " + string.Join(", ", primes));

var fb = new List<string>();
for (int i = 1; i <= 15; i++)
{
    fb.Add((i % 3 == 0, i % 5 == 0) switch
    {
        (true, true) => "FizzBuzz",
        (true, false) => "Fizz",
        (false, true) => "Buzz",
        _ => i.ToString()
    });
}
Console.WriteLine(string.Join(" ", fb));

decimal ElectricBill(int kwh)
{
    int t1 = Math.Min(kwh, 100);
    int t2 = Math.Max(0, Math.Min(kwh - 100, 200));
    int t3 = Math.Max(0, kwh - 300);
    return t1 * 0.12m + t2 * 0.16m + t3 * 0.22m;
}
Console.WriteLine($"Bill 350 kWh: {ElectricBill(350):F2}");
""", output=r"""
Shipping 3.2kg: 12.00, 25kg: 40.00
Primes < 30: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
Bill 350 kWh: 55.00
""", explain=r"""
- Tuple pattern `(i % 3 == 0, i % 5 == 0)` in a `switch` expression makes FizzBuzz declarative and impossible to misorder.
"""),
])

QUIZ = L("Quiz: Control Flow", 20, r"""
## Learning objectives

- test your understanding of `if`, `switch` statements, `switch` expressions, and C# loop constructs.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What happens in C# if a non-empty `case` inside a `switch` statement omits `break` (or `return`/`throw`)?", 2,
      "C# forbids implicit fall-through between non-empty cases and rejects the code at compile time.",
      options=["It falls through to the next case", "It logs a runtime warning", "It fails to compile", "It executes default"]),
    Q("truefalse", "Writing `if (x)` where `x` is an `int` compiles in C# just like in C++.", False,
      "C# requires a `bool` expression inside `if`, `while`, and `for` conditions; write `if (x != 0)`."),
    Q("fill", "In a C# `switch` expression, which symbol represents the catch-all default arm?", "_",
      "The discard pattern `_` matches any remaining value."),
    Q("mcq", "Which loop guarantees its body executes at least once even if the condition is initially false?", 1,
      "`do { ... } while (cond);` evaluates the condition after each iteration.",
      options=["while", "do-while", "for", "foreach"]),
    Q("debug", "Why does modifying a `List<int>` with `list.Remove(x)` inside `foreach (int x in list)` fail at runtime?",
      "`foreach` uses an enumerator that detects collection modification and throws `InvalidOperationException`. Use `list.RemoveAll(...)` or iterate backward with `for`.",
      "Never add or remove elements on a collection while iterating over it with `foreach`."),
    Q("output", "What does `Console.WriteLine(5 switch { >= 10 => \"A\", >= 4 => \"B\", _ => \"C\" });` print?", "B",
      "5 fails `>= 10` and matches `>= 4`, yielding `B`."),
    Q("short", "Why does the C# compiler reject placing `>= 60 => \"D\"` before `>= 90 => \"A\"` in a `switch` expression?",
      "Every value `>= 90` already matches `>= 60`, making the `>= 90` arm unreachable — C# flags unreachable pattern arms as compile errors.",
      "Order `switch` expression arms from most specific to most general."),
])

ASSIGN = L("Assignment: Number Analyser & Menu Processor", 55, r"""
## Learning objectives

- combine loops, `switch` expressions, prime checking, and input-driven menu dispatch in one complete C# program,
- handle empty or invalid inputs cleanly without runtime crashes,
- format summary statistics accurately.

## Design notes and edge cases

Read a sequence of command tokens from standard input (`add <n>`, `stats`, `primes`, `quit`) or process a batch of commands cleanly using a `while` loop and `switch` statement/expression. Maintain a `List<int>` of numbers, handle empty-list `stats` gracefully (`No numbers recorded.`), and verify prime numbers, count, sum, min, and max accurately. Notice how `case "add" when parts.Length == 2 && int.TryParse(parts[1], out int val):` validates syntax and parses numbers safely in a single guarded pattern without throwing `FormatException` on malformed user text, while `long sum` guards integer summation against 32-bit signed overflow when summing many large entries.
""", assignment={
    "title": "Number analyser with command loop",
    "brief": "Write a C# program that processes a stream of `add`, `stats`, `primes`, and `quit` commands from `Console.ReadLine()` using loops and `switch` dispatch.",
    "requirements": [
        "Loop reading lines until `null` or `\"quit\"` using a `while` loop.",
        "Support `add <int>`, `stats` (count, sum, min, max, even count), `primes` (list primes in insertion order), and unknown-command feedback.",
        "Handle `stats` when zero numbers have been added without throwing exceptions.",
        "Use a helper `bool IsPrime(int n)` checking divisors up to `d * d <= n`.",
        "Compile cleanly with zero warnings under .NET 8.",
    ],
    "rubric": [("Command loop & switch dispatch", 25), ("Accurate stats & empty-list guard", 25),
               ("Prime detection helper", 25), ("Clean formatting & unknown command message", 15),
               ("Readable structure & naming", 10)],
    "hints": ["Split each trimmed input line with `line.Split(' ', StringSplitOptions.RemoveEmptyEntries)`."],
    "solution": C("Command-driven number analyser reference solution", r"""
bool IsPrime(int n)
{
    if (n < 2) return false;
    for (int d = 2; d * d <= n; d++)
    {
        if (n % d == 0) return false;
    }
    return true;
}

var nums = new List<int>();
while (Console.ReadLine() is string raw)
{
    string[] parts = raw.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
    if (parts.Length == 0) continue;
    if (parts[0] == "quit") break;

    switch (parts[0])
    {
        case "add" when parts.Length == 2 && int.TryParse(parts[1], out int val):
            nums.Add(val);
            break;
        case "stats":
            if (nums.Count == 0)
            {
                Console.WriteLine("No numbers recorded.");
                break;
            }
            long sum = 0;
            int min = nums[0], max = nums[0], evens = 0;
            foreach (int x in nums)
            {
                sum += x;
                if (x < min) min = x;
                if (x > max) max = x;
                if (x % 2 == 0) evens++;
            }
            Console.WriteLine($"count={nums.Count}, sum={sum}, min={min}, max={max}, evens={evens}");
            break;
        case "primes":
            var found = new List<int>();
            foreach (int x in nums)
            {
                if (IsPrime(x)) found.Add(x);
            }
            Console.WriteLine($"primes ({found.Count}): {string.Join(" ", found)}");
            break;
        default:
            Console.WriteLine($"Unknown command: {raw}");
            break;
    }
}
""", output=r"""
No numbers recorded.
count=5, sum=46, min=2, max=15, evens=1
primes (3): 2 7 13
Unknown command: help
""", explain=r"""
- `case "add" when ...` uses a C# pattern guard to validate both argument count and integer parsing cleanly.
""", stdin="stats\nadd 9\nadd 2\nadd 15\nadd 7\nadd 13\nstats\nprimes\nhelp\nquit\n"),
})

MODULE = M("Control Flow: Conditionals and Loops", "if/else, switch statements and switch expressions, for, while, do-while, foreach, break and continue.", [
    S("Concepts", "Conditionals, switch expressions and loops.", [L1, L2]),
    S("Practice", "Graded control-flow exercises.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 3.", [QUIZ, ASSIGN]),
])
