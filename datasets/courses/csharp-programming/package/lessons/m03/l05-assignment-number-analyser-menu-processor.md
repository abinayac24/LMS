## Learning objectives

- combine loops, `switch` expressions, prime checking, and input-driven menu dispatch in one complete C# program,
- handle empty or invalid inputs cleanly without runtime crashes,
- format summary statistics accurately.

## Design notes and edge cases

Read a sequence of command tokens from standard input (`add <n>`, `stats`, `primes`, `quit`) or process a batch of commands cleanly using a `while` loop and `switch` statement/expression. Maintain a `List<int>` of numbers, handle empty-list `stats` gracefully (`No numbers recorded.`), and verify prime numbers, count, sum, min, and max accurately. Notice how `case "add" when parts.Length == 2 && int.TryParse(parts[1], out int val):` validates syntax and parses numbers safely in a single guarded pattern without throwing `FormatException` on malformed user text, while `long sum` guards integer summation against 32-bit signed overflow when summing many large entries.

## Assignment: Number analyser with command loop

Write a C# program that processes a stream of `add`, `stats`, `primes`, and `quit` commands from `Console.ReadLine()` using loops and `switch` dispatch.

### Requirements

1. Loop reading lines until `null` or `"quit"` using a `while` loop.
2. Support `add <int>`, `stats` (count, sum, min, max, even count), `primes` (list primes in insertion order), and unknown-command feedback.
3. Handle `stats` when zero numbers have been added without throwing exceptions.
4. Use a helper `bool IsPrime(int n)` checking divisors up to `d * d <= n`.
5. Compile cleanly with zero warnings under .NET 8.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Command loop & switch dispatch | 25 |
| Accurate stats & empty-list guard | 25 |
| Prime detection helper | 25 |
| Clean formatting & unknown command message | 15 |
| Readable structure & naming | 10 |

### Hints

- Split each trimmed input line with `line.Split(' ', StringSplitOptions.RemoveEmptyEntries)`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Command-driven number analyser reference solution

```csharp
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
```

Input used for this run:

```text
stats
add 9
add 2
add 15
add 7
add 13
stats
primes
help
quit
```

Expected output:

```text
No numbers recorded.
count=5, sum=46, min=2, max=15, evens=1
primes (3): 2 7 13
Unknown command: help
```

- `case "add" when ...` uses a C# pattern guard to validate both argument count and integer parsing cleanly.
