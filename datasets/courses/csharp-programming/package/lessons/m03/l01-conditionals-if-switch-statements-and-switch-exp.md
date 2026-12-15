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

#### Example: if/else, switch statement and relational switch expression

```csharp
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
```

Expected output:

```text
95 -> A (Pass)
82 -> B (Pass)
74 -> C (Pass)
58 -> F (Retake)
Write access granted
```

- Empty stacked cases (`case "admin": case "editor":`) share one handler cleanly; non-empty cases require `break`.
- Relational patterns (`>= 90`) inside `switch` expressions must list stricter conditions before broader ones.
