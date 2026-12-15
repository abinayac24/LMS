## Learning objectives

- Process arrays with loops without built-in helpers.
- Combine `List<T>`, `HashSet<T>`, `Stack<T>` and `Dictionary<TKey, TValue>` to solve problems.
- Recognise and fix the two most common collection bugs.

Try each exercise before reading its solution.

## Exercise 1 (beginner): temperature statistics

Given `int[] temperatures = { 12, 17, 9, 21, 15 };`, print the highest, the lowest and the average temperature
(one decimal) using one `for` or `foreach` loop and **no** `Max`, `Min` or `Average` methods.

## Exercise 2 (intermediate): remove duplicates, keep the order

Given the tags `"csharp", "dotnet", "csharp", "linq", "dotnet", "async"`, print them without duplicates **in the
order of their first appearance**. A `HashSet` alone loses the order; combine it with a `List`.

## Exercise 3 (advanced): balanced brackets

Write a method `static bool IsBalanced(string text)` that returns `true` when every `(`, `[` and `{` in `text` is
closed by the matching bracket in the right order. Test it with `"(a[b]{c})"`, `"(]"`, `"(("`, `"x = {1, [2, 3]}"`
and the empty string. *Hint:* push every opening bracket on a `Stack<char>`; on a closing bracket, the top of the
stack must be its partner.

## Exercise 4 (debugging): two classic bugs

Both fragments compile but crash at run time. Explain why, then fix them.

```csharp
int[] values = { 4, 8, 15 };
int sum = 0;
for (int i = 0; i <= values.Length; i++)
{
    sum += values[i];
}
```

```csharp
var names = new List<string> { "Ann", "", "Bo", "" };
foreach (string name in names)
{
    if (name == "")
    {
        names.Remove(name);
    }
}
```

## Exercise 5 (real-world scenario): warehouse stock check

A warehouse keeps the stock of each item and a minimum level. Print a report with the columns Item, Stock, Min and
Status (`ok`, `REORDER` below the minimum, `OUT OF STOCK` at zero), then a list of purchase orders: for each item
below its minimum, order enough to reach **twice** the minimum, and print the total number of units to order.
Data: bolts 120 (min 50), nuts 30 (min 40), washers 0 (min 25), screws 75 (min 75).

#### Example: Solution 1: temperature statistics

```csharp
int[] temperatures = { 12, 17, 9, 21, 15 };

int highest = temperatures[0];
int lowest = temperatures[0];
int sum = 0;
foreach (int t in temperatures)
{
    if (t > highest) highest = t;
    if (t < lowest) lowest = t;
    sum += t;
}
double average = (double)sum / temperatures.Length;

Console.WriteLine($"Highest: {highest}");
Console.WriteLine($"Lowest: {lowest}");
Console.WriteLine($"Average: {average:F1}");
```

Expected output:

```text
Highest: 21
Lowest: 9
Average: 14.8
```

- Starting `highest` and `lowest` at the first element (not at 0) makes the code correct for negative values too.
- The sum is 74; 74 / 5 = 14.8.

#### Example: Solution 2: distinct tags in order

```csharp
string[] tags = { "csharp", "dotnet", "csharp", "linq", "dotnet", "async" };

var seen = new HashSet<string>();
var distinct = new List<string>();
foreach (string tag in tags)
{
    if (seen.Add(tag))
    {
        distinct.Add(tag);
    }
}

Console.WriteLine(string.Join(", ", distinct));
Console.WriteLine($"{tags.Length - distinct.Count} duplicates removed");
```

Expected output:

```text
csharp, dotnet, linq, async
2 duplicates removed
```

- `seen.Add(tag)` returns `true` only the first time a tag appears, so the list receives each tag once, in order of
  first appearance.
- The set gives fast membership checks; the list keeps the order.

#### Example: Solution 3: balanced brackets with a stack

```csharp
string[] tests = { "(a[b]{c})", "(]", "((", "x = {1, [2, 3]}", "" };
foreach (string test in tests)
{
    Console.WriteLine($"\"{test}\" -> {IsBalanced(test)}");
}

static bool IsBalanced(string text)
{
    var open = new Stack<char>();
    foreach (char c in text)
    {
        if (c == '(' || c == '[' || c == '{')
        {
            open.Push(c);
        }
        else if (c == ')' || c == ']' || c == '}')
        {
            if (open.Count == 0)
            {
                return false;
            }
            char top = open.Pop();
            if ((c == ')' && top != '(') || (c == ']' && top != '[') || (c == '}' && top != '{'))
            {
                return false;
            }
        }
    }
    return open.Count == 0;
}
```

Expected output:

```text
"(a[b]{c})" -> True
"(]" -> False
"((" -> False
"x = {1, [2, 3]}" -> True
"" -> True
```

- Every opening bracket is pushed; a closing bracket must match the most recent unclosed one, which is exactly the
  top of the stack (LIFO).
- A closing bracket with an empty stack, or a mismatched pair, means unbalanced.
- At the end, any brackets still on the stack were never closed (`"(("`).
- Other characters are ignored; an empty string is balanced.

#### Example: Solution 4: the two bugs fixed

```csharp
int[] values = { 4, 8, 15 };
int sum = 0;
for (int i = 0; i < values.Length; i++)
{
    sum += values[i];
}
Console.WriteLine($"Sum: {sum}");

var names = new List<string> { "Ann", "", "Bo", "" };
int removed = names.RemoveAll(name => name == "");
Console.WriteLine($"Removed {removed} empty names: {string.Join(", ", names)}");

var codes = new List<string> { "A1", "X9", "B2", "X7" };
for (int i = codes.Count - 1; i >= 0; i--)
{
    if (codes[i].StartsWith('X'))
    {
        codes.RemoveAt(i);
    }
}
Console.WriteLine($"Codes left: {string.Join(", ", codes)}");
```

Expected output:

```text
Sum: 27
Removed 2 empty names: Ann, Bo
Codes left: A1, B2
```

- Bug 1: `i <= values.Length` reaches index 3 of a 3-element array, throwing `IndexOutOfRangeException`. The loop
  condition must be `i < values.Length`.
- Bug 2: removing from a list inside `foreach` over the same list throws `InvalidOperationException`
  ("Collection was modified"). `RemoveAll` does the removal safely in one call.
- An alternative shown with `codes`: loop **backwards** with `for` and `RemoveAt`; removing an element then never
  shifts an element you have not visited yet.

#### Example: Solution 5: warehouse stock check

```csharp
var stock = new Dictionary<string, int>
{
    ["bolts"] = 120,
    ["nuts"] = 30,
    ["washers"] = 0,
    ["screws"] = 75,
};
var minimum = new Dictionary<string, int>
{
    ["bolts"] = 50,
    ["nuts"] = 40,
    ["washers"] = 25,
    ["screws"] = 75,
};

Console.WriteLine($"{"Item",-10}{"Stock",6}{"Min",6}  Status");
var toOrder = new List<string>();
foreach (KeyValuePair<string, int> item in stock)
{
    int min = minimum[item.Key];
    string status = item.Value == 0 ? "OUT OF STOCK" : item.Value < min ? "REORDER" : "ok";
    Console.WriteLine($"{item.Key,-10}{item.Value,6}{min,6}  {status}");
    if (item.Value < min)
    {
        toOrder.Add(item.Key);
    }
}

Console.WriteLine();
Console.WriteLine("Purchase orders:");
int totalUnits = 0;
foreach (string name in toOrder)
{
    int quantity = minimum[name] * 2 - stock[name];
    totalUnits += quantity;
    Console.WriteLine($"- order {quantity} x {name}");
}
Console.WriteLine($"Total units to order: {totalUnits}");
```

Expected output:

```text
Item       Stock   Min  Status
bolts        120    50  ok
nuts          30    40  REORDER
washers        0    25  OUT OF STOCK
screws        75    75  ok

Purchase orders:
- order 50 x nuts
- order 50 x washers
Total units to order: 100
```

- Two dictionaries share the same keys; `minimum[item.Key]` looks up the matching minimum.
- The nested conditional operator picks the status; "exactly at the minimum" (screws) is still ok.
- Items to reorder are collected in a list during the loop and processed afterwards, instead of changing a
  dictionary while iterating over it.
- The dictionary is only filled and never has entries removed, so it is enumerated in insertion order here; in
  production code that must guarantee an order, sort the keys.
