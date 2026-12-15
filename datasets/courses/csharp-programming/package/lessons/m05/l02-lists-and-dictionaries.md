## Learning objectives

By the end of this lesson you will be able to:

- explain what a generic collection is and why `List<T>` replaces most uses of arrays,
- add, insert, find, remove and sort elements of a `List<T>`,
- store key/value pairs in a `Dictionary<TKey, TValue>` and look values up safely,
- use `TryGetValue`, `ContainsKey`, `TryAdd` and the indexer correctly,
- iterate over lists and dictionaries and explain what you may not do while iterating.

## Generic collections

The namespace `System.Collections.Generic` (imported automatically by implicit usings) contains the everyday
collections. They are **generic**: the type in angle brackets says what they store.

```csharp
List<string> names = new List<string>();
List<int> numbers = new();                       // target-typed new: the type comes from the left side
var ages = new Dictionary<string, int>();        // var: the type comes from the right side
```

The compiler checks the element type: `names.Add(42)` is a compile error. Generics are covered in depth in
module 11; for now read `List<int>` as "list of int".

## List&lt;T&gt;

A `List<T>` is a resizable array. Internally it keeps an array that it replaces by a bigger one when it is full,
so adding at the end is fast. Its most important members:

| Member | Purpose |
|---|---|
| `Count` | Number of elements (arrays use `Length`) |
| `list[i]` | Read or replace the element at index `i` |
| `Add(x)`, `AddRange(items)` | Append one element / many elements |
| `Insert(i, x)` | Insert at index `i`, moving later elements one position up |
| `Remove(x)` | Remove the first element equal to `x`; returns `true` if found |
| `RemoveAt(i)` | Remove the element at index `i` |
| `Clear()` | Remove everything |
| `Contains(x)`, `IndexOf(x)` | Search (linear: checks elements one by one) |
| `Sort()`, `Reverse()` | Reorder in place |
| `ToArray()` | Copy into a new array |

Adding and removing at the **end** is cheap. `Insert(0, x)` and `RemoveAt(0)` move every other element, which is
slow for very large lists; a `Queue<T>` (next lesson) is better for first-in-first-out processing.

### Methods that take a condition

Some methods take a small function that decides for each element, written as a **lambda**: `n => n % 2 == 0`
reads "given n, is n even?". Lambdas are explained in module 12; here you only need to read them.

```csharp
numbers.RemoveAll(n => n < 0);           // remove every negative number
int firstBig = numbers.Find(n => n > 100);
bool anyZero = numbers.Exists(n => n == 0);
```

## Dictionary&lt;TKey, TValue&gt;

A **dictionary** maps unique **keys** to **values**, like a phone book maps names to numbers. Looking up a key is
very fast (it uses a hash table) no matter how many entries there are.

| Member | Purpose |
|---|---|
| `dict[key] = value` | Add the key, or **replace** its value if it already exists |
| `dict[key]` (read) | Return the value; throws `KeyNotFoundException` if the key is missing |
| `Add(key, value)` | Add; throws `ArgumentException` if the key already exists |
| `TryAdd(key, value)` | Add only if missing; returns `true`/`false`, never throws |
| `TryGetValue(key, out value)` | Safe lookup: returns `true` and the value, or `false` |
| `ContainsKey(key)` | Is the key present? |
| `Remove(key)` | Remove an entry; returns `true` if it existed |
| `Keys`, `Values`, `Count` | The keys, the values, the number of entries |

### Looking up safely

The pattern `if (dict.ContainsKey(k)) { var v = dict[k]; }` searches twice. Prefer `TryGetValue`, which searches
once:

```csharp
if (prices.TryGetValue("tea", out decimal price))
{
    Console.WriteLine(price);
}
```

`out decimal price` declares the variable in place; it receives the value when the method returns `true`.

### Iteration order

Iterating a dictionary gives `KeyValuePair<TKey, TValue>` items with `.Key` and `.Value`. The order of a
`Dictionary` is **not guaranteed** by its documentation. In practice it often follows insertion order, but after
removals new entries may fill old slots. When the order matters (reports, tests), sort the keys first, or use
`SortedDictionary<TKey, TValue>`, which always keeps its keys sorted.

### Keys must be unique and stable

Keys are compared with `Equals` and `GetHashCode`. Strings, numbers and enums work out of the box. By default
string keys are case-sensitive: `"Tea"` and `"tea"` are different keys. Pass a comparer to change that:
`new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)`.

## Modifying a collection while iterating

`foreach` over a `List<T>` or `Dictionary` must not add or remove elements of that same collection: the next step
of the loop throws `InvalidOperationException` ("Collection was modified"). Either collect the changes in a second
list and apply them after the loop, use `RemoveAll`, or loop backwards with a `for` loop and `RemoveAt`.

#### Example: A to-do list with List<T>

```csharp
List<string> tasks = new() { "Write report", "Email client" };
tasks.Add("Book meeting room");
tasks.Insert(0, "Check calendar");

Console.WriteLine($"Count: {tasks.Count}");
for (int i = 0; i < tasks.Count; i++)
{
    Console.WriteLine($"{i + 1}. {tasks[i]}");
}

bool removed = tasks.Remove("Email client");
tasks.RemoveAt(0);
Console.WriteLine($"Removed 'Email client': {removed}");
Console.WriteLine($"Contains 'Write report': {tasks.Contains("Write report")}");
Console.WriteLine($"Index of 'Book meeting room': {tasks.IndexOf("Book meeting room")}");

tasks.AddRange(new[] { "Plan sprint", "Archive files" });
tasks.Sort(StringComparer.Ordinal);
Console.WriteLine("Sorted: " + string.Join(" | ", tasks));

List<int> readings = new() { 12, -3, 40, 0, 150, -8, 75 };
int removedCount = readings.RemoveAll(n => n < 0);
Console.WriteLine($"Removed {removedCount} negative readings: {string.Join(", ", readings)}");
Console.WriteLine($"First reading above 100: {readings.Find(n => n > 100)}");
Console.WriteLine($"Any zero reading: {readings.Exists(n => n == 0)}");
```

Expected output:

```text
Count: 4
1. Check calendar
2. Write report
3. Email client
4. Book meeting room
Removed 'Email client': True
Contains 'Write report': True
Index of 'Book meeting room': 1
Sorted: Archive files | Book meeting room | Plan sprint | Write report
Removed 2 negative readings: 12, 40, 0, 150, 75
First reading above 100: 150
Any zero reading: True
```

- The collection initializer `{ ... }` adds two tasks; `Add` appends, `Insert(0, ...)` puts a task first.
- `Remove` deletes by value and reports whether it found it; `RemoveAt(0)` deletes "Check calendar".
- After the removals the list is `Write report, Book meeting room`, so `IndexOf` returns 1.
- `Sort(StringComparer.Ordinal)` sorts by character codes, independent of the user's language settings.
- `RemoveAll(n => n < 0)` removes -3 and -8 and returns how many it removed.
- `Find` returns the first match (150); `Exists` answers yes or no.

#### Example: Counting words with a Dictionary

```csharp
string text = "the cat and the dog and the bird";
var counts = new Dictionary<string, int>();

foreach (string word in text.Split(' '))
{
    if (counts.TryGetValue(word, out int current))
    {
        counts[word] = current + 1;
    }
    else
    {
        counts[word] = 1;
    }
}

Console.WriteLine($"Words: {text.Split(' ').Length}, distinct: {counts.Count}");

var keys = new List<string>(counts.Keys);
keys.Sort(StringComparer.Ordinal);
foreach (string key in keys)
{
    Console.WriteLine($"{key,-5} {counts[key]}");
}

Console.WriteLine($"Contains 'cat': {counts.ContainsKey("cat")}");
Console.WriteLine($"Contains 'Cat': {counts.ContainsKey("Cat")}");
```

Expected output:

```text
Words: 8, distinct: 5
and   2
bird  1
cat   1
dog   1
the   3
Contains 'cat': True
Contains 'Cat': False
```

- `text.Split(' ')` breaks the sentence into words (module 6 covers splitting in detail).
- `TryGetValue` finds the current count in one lookup; the indexer `counts[word] = ...` then stores the new count,
  adding the key the first time.
- The keys are copied into a list and sorted, so the report order does not depend on the dictionary's internals.
- `{key,-5}` left-aligns each word in 5 characters.
- String keys are case-sensitive by default, so `"Cat"` is not found.

#### Example: A price list: adding, updating and safe lookups

```csharp
var prices = new Dictionary<string, decimal>
{
    ["coffee"] = 2.50m,
    ["tea"] = 1.80m,
};

prices["muffin"] = 3.25m;               // adds a new key
prices["tea"] = 1.95m;                  // replaces the existing value
bool added = prices.TryAdd("coffee", 9.99m);
Console.WriteLine($"TryAdd coffee again: {added}");
Console.WriteLine($"coffee still costs {prices["coffee"]:F2}");

if (prices.TryGetValue("juice", out decimal juicePrice))
{
    Console.WriteLine($"Juice: {juicePrice:F2}");
}
else
{
    Console.WriteLine("Juice is not on the menu.");
}

try
{
    decimal cake = prices["cake"];
    Console.WriteLine(cake);
}
catch (KeyNotFoundException)
{
    Console.WriteLine("Reading prices[\"cake\"] threw KeyNotFoundException.");
}

bool wasRemoved = prices.Remove("muffin");
Console.WriteLine($"Removed muffin: {wasRemoved}, entries left: {prices.Count}");

var names = new List<string>(prices.Keys);
names.Sort(StringComparer.Ordinal);
foreach (string name in names)
{
    Console.WriteLine($"{name}: {prices[name]:F2}");
}
```

Expected output:

```text
TryAdd coffee again: False
coffee still costs 2.50
Juice is not on the menu.
Reading prices["cake"] threw KeyNotFoundException.
Removed muffin: True, entries left: 2
coffee: 2.50
tea: 1.95
```

- The index initializer `["coffee"] = 2.50m` fills the dictionary when it is created; `m` makes the literal a
  `decimal`, the right type for money.
- Assigning through the indexer adds or replaces; `TryAdd` refuses to replace and returns `false`.
- `TryGetValue` is the safe lookup; reading a missing key with the indexer throws `KeyNotFoundException`, caught
  here with `try`/`catch` (exceptions are covered in module 10).
- `:F2` always prints two decimal places.

## Common mistakes

- **Using `Length` on a list** (it is `Count`) or `Count` on an array (it is `Length`).
- **Reading `dict[key]` for a key that may be missing.** Use `TryGetValue`, or check `ContainsKey` first.
- **Calling `Add` for a key that already exists.** It throws; use the indexer to replace or `TryAdd` to keep the
  old value.
- **Relying on dictionary order** in output or tests. Sort the keys or use `SortedDictionary`.
- **Removing items inside `foreach`** over the same list or dictionary (`InvalidOperationException`).
- **Using `float`/`double` for prices.** Use `decimal` for money: `0.1 + 0.2` is not exactly `0.3` in `double`.

## Key points

- `List<T>` is a growable array: `Add`, `Insert`, `Remove`, `RemoveAt`, `Sort`, `Count`.
- `Dictionary<TKey, TValue>` maps unique keys to values with fast lookups; prefer `TryGetValue`.
- Never change a collection while a `foreach` is iterating over it.
