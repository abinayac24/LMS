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

#### Example: for, foreach, while GCD and break/continue

```csharp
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
```

Expected output:

```text
Odd sum 1..9: 25
GCD(84, 36) = 12
Found tag: dotnet
```

- Tuple swap `(a, b) = (b, a % b)` updates both variables concurrently without a temporary variable.
- `continue` skips even numbers; `break` exits `foreach` as soon as `"dotnet"` is found.
