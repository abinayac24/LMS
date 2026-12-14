MODULE = {
    "title": "Arrays and Collections",
    "description": "Single, multi-dimensional and jagged arrays, the Array class, List<T>, Dictionary<TKey,TValue>, HashSet<T>, Queue<T>, Stack<T>, collection expressions and how to choose the right collection.",
    "sections": [
        {
            "title": "Concepts",
            "description": "Arrays, lists, dictionaries, sets, queues and stacks.",
            "lessons": [
                {
                    "title": "Arrays: Single, Multi-dimensional and Jagged",
                    "minutes": 50,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- declare, create and initialise one-dimensional arrays and read and write their elements,
- use `Length`, indexes from the end (`^1`) and ranges (`1..4`),
- use the static methods of the `Array` class: `Sort`, `Reverse`, `IndexOf`, `Copy`, `Fill`,
- work with rectangular (multi-dimensional) arrays such as `int[,]`,
- build jagged arrays (`int[][]`) whose rows have different lengths,
- explain the default values of array elements and why indexes outside the array throw an exception.

## Why arrays?

So far every value has had its own variable. A program that stores the marks of 30 students would need 30
variables and 30 almost identical lines of code. An **array** stores a fixed number of values of the **same type**
under one name; each value is an **element** reached by its **index**, starting at **0**.

## Declaring and creating arrays

```csharp
int[] scores = new int[5];                 // five ints, all 0
string[] days = { "Mon", "Tue", "Wed" };   // size 3 inferred from the initialiser
double[] prices = new double[] { 1.5, 2.25 };
int[] primes = [2, 3, 5, 7];               // collection expression (C# 12), see lesson 3
```

The type is written `int[]` ("array of int"). `new int[5]` allocates the array; its **length is fixed** for the
rest of its life. If you need to add or remove elements, use a `List<T>` (next lesson).

### Default values

A new array is never filled with garbage: every element gets the **default value** of its type.

| Element type | Default value |
|---|---|
| `int`, `long`, `double`, `decimal` | `0` |
| `bool` | `false` |
| `char` | `'\0'` (the character with code 0) |
| `string` and other reference types | `null` |

### Indexing, `Length`, indexes from the end and ranges

- `scores[0]` is the first element, `scores[scores.Length - 1]` the last.
- `scores[^1]` is a shorter way to write "the last element"; `^2` is the one before it.
- `scores[1..4]` creates a **new** array with the elements at indexes 1, 2 and 3 (the end of a range is
  exclusive). `scores[..2]` means "the first two", `scores[3..]` "from index 3 to the end".

Reading or writing outside `0 .. Length - 1` does not silently corrupt memory as in C: the runtime checks every
access and throws an `IndexOutOfRangeException`. That is safer, but it still stops your program, so keep loops
within the bounds (`i < array.Length`, never `<=`).

### Arrays are reference types

An array variable holds a **reference** to the array object. `int[] b = a;` does not copy the elements; `a` and `b`
then refer to the same array and a change through `b` is visible through `a`. To copy, use `Array.Copy`, the
`Clone()` method or a range (`a[..]`).

## The Array class

`System.Array` provides static helper methods that work on any array:

| Method | What it does |
|---|---|
| `Array.Sort(a)` | Sorts the elements in ascending order (in place) |
| `Array.Reverse(a)` | Reverses the order (in place) |
| `Array.IndexOf(a, x)` | Index of the first element equal to `x`, or `-1` |
| `Array.Copy(src, dest, n)` | Copies the first `n` elements of `src` into `dest` |
| `Array.Fill(a, x)` | Sets every element to `x` |
| `Array.Resize(ref a, n)` | Creates a new array of length `n`, copies the elements and replaces `a` |
| `Array.Exists(a, predicate)` | `true` if any element satisfies a condition |

"In place" means the original array is changed; the method returns nothing.

## Multi-dimensional (rectangular) arrays

A table with rows and columns can be stored in a **rectangular array**. The comma inside the brackets gives the
number of dimensions:

```csharp
int[,] grid = new int[3, 4];      // 3 rows, 4 columns, 12 elements
grid[1, 2] = 7;                   // row 1, column 2
```

- `grid.Rank` is the number of dimensions (2).
- `grid.GetLength(0)` is the number of rows, `grid.GetLength(1)` the number of columns.
- `grid.Length` is the **total** number of elements (12), not the number of rows.

Every row has the same length; that is what "rectangular" means. Three dimensions (`int[,,]`) work the same way.

## Jagged arrays

A **jagged array** is an array of arrays: `int[][]`. Each element is itself an `int[]` that you create separately,
so rows can have different lengths. Use it for data such as "the marks of each student" when students took
different numbers of tests, or for triangular shapes.

```csharp
int[][] rows = new int[3][];      // three rows, each still null
rows[0] = new int[] { 1 };
rows[1] = new int[] { 1, 2, 3 };
rows[2] = new int[2];
```

`rows.Length` is the number of rows; `rows[1].Length` the length of row 1. Note the different syntax:
`grid[1, 2]` for rectangular arrays, `rows[1][2]` for jagged arrays.

| | Rectangular `int[,]` | Jagged `int[][]` |
|---|---|---|
| Row lengths | All equal | Can differ |
| Element access | `a[r, c]` | `a[r][c]` |
| Number of rows | `a.GetLength(0)` | `a.Length` |
| Creation | One `new` | One `new` for the outer array plus one per row |
''',
                    "code": [
                        {
                            "name": "One-dimensional arrays and the Array class",
                            "source": r'''int[] scores = { 72, 88, 65, 91, 80 };

Console.WriteLine($"Count: {scores.Length}");
Console.WriteLine($"First: {scores[0]}, last: {scores[^1]}");

int total = 0;
foreach (int score in scores)
{
    total += score;
}
Console.WriteLine($"Total: {total}, average: {(double)total / scores.Length:F1}");

Array.Sort(scores);
Console.WriteLine("Sorted: " + string.Join(", ", scores));
Array.Reverse(scores);
Console.WriteLine("Descending: " + string.Join(", ", scores));
Console.WriteLine($"Index of 80: {Array.IndexOf(scores, 80)}");
Console.WriteLine($"Index of 50: {Array.IndexOf(scores, 50)}");

int[] topThree = new int[3];
Array.Copy(scores, topThree, 3);
Console.WriteLine("Top three: " + string.Join(", ", topThree));
Console.WriteLine("Range [1..4]: " + string.Join(", ", scores[1..4]));

string[] names = new string[3];
int[] zeros = new int[4];
Console.WriteLine($"Default string element is null: {names[0] is null}");
Console.WriteLine("Default ints: " + string.Join(" ", zeros));

int[] alias = scores;
alias[0] = 100;
Console.WriteLine($"scores[0] after changing alias[0]: {scores[0]}");''',
                            "output": r'''Count: 5
First: 72, last: 80
Total: 396, average: 79.2
Sorted: 65, 72, 80, 88, 91
Descending: 91, 88, 80, 72, 65
Index of 80: 2
Index of 50: -1
Top three: 91, 88, 80
Range [1..4]: 88, 80, 72
Default string element is null: True
Default ints: 0 0 0 0
scores[0] after changing alias[0]: 100''',
                            "explain": r'''- The initialiser `{ 72, 88, 65, 91, 80 }` creates an array of length 5.
- `scores[^1]` is the last element (80 before sorting).
- `(double)total / scores.Length` converts before dividing, so the average is 79.2, not 79; `:F1` prints one
  decimal place.
- `Array.Sort` and `Array.Reverse` change the array itself. After them, 80 is at index 2.
- `Array.IndexOf` returns `-1` when the value is missing.
- `Array.Copy(scores, topThree, 3)` copies the first three elements of the descending array.
- `scores[1..4]` contains indexes 1, 2 and 3; the end of a range is exclusive.
- New arrays are filled with default values: `null` for strings, `0` for ints.
- `alias = scores` copies the reference, not the elements, so `alias[0] = 100` changes `scores[0]` too.''',
                        },
                        {
                            "name": "A rectangular array as a sales table",
                            "source": r'''int[,] sales =
{
    { 120, 135, 150 },
    { 90, 110, 95 },
};
string[] stores = { "North", "South" };
string[] months = { "Jan", "Feb", "Mar" };

int rows = sales.GetLength(0);
int columns = sales.GetLength(1);
Console.WriteLine($"Rank: {sales.Rank}, rows: {rows}, columns: {columns}, cells: {sales.Length}");
Console.WriteLine();

Console.Write($"{"Store",-6}");
foreach (string month in months)
{
    Console.Write($"{month,6}");
}
Console.WriteLine($"{"Total",7}");

int[] columnTotals = new int[columns];
for (int r = 0; r < rows; r++)
{
    int rowTotal = 0;
    Console.Write($"{stores[r],-6}");
    for (int c = 0; c < columns; c++)
    {
        Console.Write($"{sales[r, c],6}");
        rowTotal += sales[r, c];
        columnTotals[c] += sales[r, c];
    }
    Console.WriteLine($"{rowTotal,7}");
}

int grandTotal = 0;
Console.Write($"{"All",-6}");
foreach (int columnTotal in columnTotals)
{
    Console.Write($"{columnTotal,6}");
    grandTotal += columnTotal;
}
Console.WriteLine($"{grandTotal,7}");''',
                            "output": r'''Rank: 2, rows: 2, columns: 3, cells: 6

Store    Jan   Feb   Mar  Total
North    120   135   150    405
South     90   110    95    295
All      210   245   245    700''',
                            "explain": r'''- `int[,]` declares a two-dimensional array; the nested initialiser fixes 2 rows and 3 columns.
- `GetLength(0)` and `GetLength(1)` give the size of each dimension; `Length` (6) counts all cells.
- `{value,6}` right-aligns in 6 characters, `{value,-6}` left-aligns, so the columns line up.
- The nested loop visits every cell with `sales[r, c]`, building row totals and, in a separate array,
  column totals.''',
                        },
                        {
                            "name": "A jagged array: Pascal's triangle",
                            "source": r'''int[][] triangle = new int[5][];

for (int row = 0; row < triangle.Length; row++)
{
    triangle[row] = new int[row + 1];
    triangle[row][0] = 1;
    triangle[row][row] = 1;
    for (int col = 1; col < row; col++)
    {
        triangle[row][col] = triangle[row - 1][col - 1] + triangle[row - 1][col];
    }
}

foreach (int[] values in triangle)
{
    Console.WriteLine(string.Join(" ", values));
}

int[] lengths = new int[triangle.Length];
for (int i = 0; i < triangle.Length; i++)
{
    lengths[i] = triangle[i].Length;
}
Console.WriteLine("Row lengths: " + string.Join(", ", lengths));''',
                            "output": r'''1
1 1
1 2 1
1 3 3 1
1 4 6 4 1
Row lengths: 1, 2, 3, 4, 5''',
                            "explain": r'''- `new int[5][]` creates the outer array of five rows; each row starts as `null`.
- Each row is created with its own length (`row + 1`), which is impossible with a rectangular array.
- The first and last elements of a row are 1; each inner element is the sum of the two elements above it.
- `foreach (int[] values in triangle)` visits the rows; `string.Join` prints each row on one line.''',
                        },
                    ],
                    "after": r'''## Common mistakes

- **Looping with `i <= array.Length`.** The last valid index is `Length - 1`; `<=` throws
  `IndexOutOfRangeException` on the final iteration.
- **Expecting `=` to copy an array.** It copies the reference; both variables then share one array.
- **Using `Length` for the rows of a rectangular array.** `grid.Length` is the total cell count; use
  `GetLength(0)`.
- **Forgetting to create the rows of a jagged array.** `new int[3][]` gives three `null` rows; `rows[0][0] = 1`
  then throws `NullReferenceException`.
- **Trying to grow an array.** Arrays have a fixed length. Use `List<T>` when the number of elements changes.
- **Printing an array directly.** `Console.WriteLine(scores)` prints `System.Int32[]`; use `string.Join`.

## Key points

- Arrays have a fixed length, zero-based indexes and default-initialised elements.
- `^1` is the last element; `a[1..4]` is a new array with indexes 1 to 3.
- `int[,]` is a rectangular table, `int[][]` an array of independent rows.
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/arrays", "Arrays (C# language reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/api/system.array", "Array class (.NET API reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/member-access-operators", "Member access operators, indexes and ranges (Microsoft Learn)"),
                    ],
                },
                {
                    "title": "Lists and Dictionaries",
                    "minutes": 50,
                    "body": r'''## Learning objectives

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
''',
                    "code": [
                        {
                            "name": "A to-do list with List<T>",
                            "source": r'''List<string> tasks = new() { "Write report", "Email client" };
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
Console.WriteLine($"Any zero reading: {readings.Exists(n => n == 0)}");''',
                            "output": r'''Count: 4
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
Any zero reading: True''',
                            "explain": r'''- The collection initializer `{ ... }` adds two tasks; `Add` appends, `Insert(0, ...)` puts a task first.
- `Remove` deletes by value and reports whether it found it; `RemoveAt(0)` deletes "Check calendar".
- After the removals the list is `Write report, Book meeting room`, so `IndexOf` returns 1.
- `Sort(StringComparer.Ordinal)` sorts by character codes, independent of the user's language settings.
- `RemoveAll(n => n < 0)` removes -3 and -8 and returns how many it removed.
- `Find` returns the first match (150); `Exists` answers yes or no.''',
                        },
                        {
                            "name": "Counting words with a Dictionary",
                            "source": r'''string text = "the cat and the dog and the bird";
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
Console.WriteLine($"Contains 'Cat': {counts.ContainsKey("Cat")}");''',
                            "output": r'''Words: 8, distinct: 5
and   2
bird  1
cat   1
dog   1
the   3
Contains 'cat': True
Contains 'Cat': False''',
                            "explain": r'''- `text.Split(' ')` breaks the sentence into words (module 6 covers splitting in detail).
- `TryGetValue` finds the current count in one lookup; the indexer `counts[word] = ...` then stores the new count,
  adding the key the first time.
- The keys are copied into a list and sorted, so the report order does not depend on the dictionary's internals.
- `{key,-5}` left-aligns each word in 5 characters.
- String keys are case-sensitive by default, so `"Cat"` is not found.''',
                        },
                        {
                            "name": "A price list: adding, updating and safe lookups",
                            "source": r'''var prices = new Dictionary<string, decimal>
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
}''',
                            "output": r'''TryAdd coffee again: False
coffee still costs 2.50
Juice is not on the menu.
Reading prices["cake"] threw KeyNotFoundException.
Removed muffin: True, entries left: 2
coffee: 2.50
tea: 1.95''',
                            "explain": r'''- The index initializer `["coffee"] = 2.50m` fills the dictionary when it is created; `m` makes the literal a
  `decimal`, the right type for money.
- Assigning through the indexer adds or replaces; `TryAdd` refuses to replace and returns `false`.
- `TryGetValue` is the safe lookup; reading a missing key with the indexer throws `KeyNotFoundException`, caught
  here with `try`/`catch` (exceptions are covered in module 10).
- `:F2` always prints two decimal places.''',
                        },
                    ],
                    "after": r'''## Common mistakes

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
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.list-1", "List<T> class (.NET API reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.dictionary-2", "Dictionary<TKey,TValue> class (.NET API reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/iteration-statements", "Iteration statements: for, foreach, do, while (Microsoft Learn)"),
                    ],
                },
                {
                    "title": "Sets, Queues, Stacks and Choosing a Collection",
                    "minutes": 45,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- remove duplicates and compare groups with `HashSet<T>` and its set operations,
- process items first-in-first-out with `Queue<T>` and last-in-first-out with `Stack<T>`,
- create any collection with C# 12 collection expressions and the spread element `..`,
- choose the right collection for a task by comparing their strengths.

## HashSet&lt;T&gt;: unique elements

A **set** holds each value at most once and answers "is this value in the set?" very quickly. `Add` returns
`false` when the value is already present instead of adding a duplicate.

| Operation | Method | Result |
|---|---|---|
| Union | `a.UnionWith(b)` | Elements in `a` **or** `b` |
| Intersection | `a.IntersectWith(b)` | Elements in `a` **and** `b` |
| Difference | `a.ExceptWith(b)` | Elements in `a` but **not** in `b` |
| Symmetric difference | `a.SymmetricExceptWith(b)` | Elements in exactly one of them |
| Subset test | `a.IsSubsetOf(b)` | `true` if every element of `a` is in `b` |
| Overlap test | `a.Overlaps(b)` | `true` if they share at least one element |

The `...With` methods **modify** the set they are called on. To keep the original, copy it first:
`var both = new HashSet<string>(a); both.IntersectWith(b);`.

A `HashSet<T>` has no indexes and no defined order. If you need the elements in order, copy them into a list and
sort it, or use `SortedSet<T>`.

## Queue&lt;T&gt;: first in, first out

A queue models a waiting line: the first element added is the first one taken out (**FIFO**). Use it for jobs
waiting to be processed, customers in line, messages to send.

| Method | Purpose |
|---|---|
| `Enqueue(x)` | Add at the back |
| `Dequeue()` | Remove and return the front element; throws if empty |
| `Peek()` | Return the front element without removing it; throws if empty |
| `TryDequeue(out x)`, `TryPeek(out x)` | Safe versions that return `false` when the queue is empty |
| `Count` | Number of waiting elements |

## Stack&lt;T&gt;: last in, first out

A stack works like a pile of plates: you add (**push**) and remove (**pop**) at the top, so the last element
added comes out first (**LIFO**). Typical uses: undo history, the browser's Back button, checking matching brackets,
evaluating expressions.

| Method | Purpose |
|---|---|
| `Push(x)` | Put on top |
| `Pop()` | Remove and return the top; throws if empty |
| `Peek()` | Look at the top without removing it |
| `TryPop(out x)`, `TryPeek(out x)` | Safe versions |

A `foreach` over a stack visits elements from top to bottom; over a queue from front to back.

## Collection expressions and initializers

C# 12 adds **collection expressions**: square brackets that create any collection type, chosen by the target type.

```csharp
int[] numbers = [1, 2, 3];
List<string> colours = ["red", "green"];
HashSet<int> unique = [1, 2, 2, 3];      // duplicates ignored: 3 elements
int[] empty = [];
int[] combined = [.. numbers, 4, 5];     // the spread element .. copies all elements of numbers
```

Older code uses **collection initializers**, which call `Add` for each item and also work for dictionaries:

```csharp
var stock = new Dictionary<string, int> { { "apples", 10 }, { "pears", 4 } };
var stock2 = new Dictionary<string, int> { ["apples"] = 10, ["pears"] = 4 };
```

## Choosing a collection

| You need ... | Use |
|---|---|
| A fixed number of elements, maximum speed, or a grid | Array (`T[]`, `T[,]`) |
| An ordered, growable list accessed by position | `List<T>` |
| Lookup of a value by a key | `Dictionary<TKey, TValue>` |
| Lookup by key with keys always sorted | `SortedDictionary<TKey, TValue>` |
| Unique values, fast "contains", set operations | `HashSet<T>` (sorted: `SortedSet<T>`) |
| Process in arrival order | `Queue<T>` |
| Process most recent first, undo | `Stack<T>` |
| Highest-priority element first | `PriorityQueue<TElement, TPriority>` |

Speed in practice: `Contains` on a `List<T>` checks every element, so it slows down as the list grows; on a
`HashSet<T>` or the keys of a `Dictionary` it takes about the same time regardless of size. For a few dozen
elements the difference does not matter; for tens of thousands it does.

When a method only needs to *read* a collection, declare its parameter as `IEnumerable<T>` or
`IReadOnlyList<T>`: callers can then pass an array, a list or any other collection (interfaces are module 9).
''',
                    "code": [
                        {
                            "name": "Set operations with HashSet<T>",
                            "source": r'''var courseA = new HashSet<string> { "ana", "ben", "chen", "dara" };
var courseB = new HashSet<string> { "chen", "dara", "eli" };

bool addedAgain = courseA.Add("ben");
Console.WriteLine($"Adding ben again: {addedAgain}, count: {courseA.Count}");
Console.WriteLine($"Is eli in course A? {courseA.Contains("eli")}");

var both = new HashSet<string>(courseA);
both.IntersectWith(courseB);
var either = new HashSet<string>(courseA);
either.UnionWith(courseB);
var onlyA = new HashSet<string>(courseA);
onlyA.ExceptWith(courseB);

Console.WriteLine($"In both courses: {Sorted(both)}");
Console.WriteLine($"In either course: {Sorted(either)}");
Console.WriteLine($"Only in course A: {Sorted(onlyA)}");
Console.WriteLine($"Courses overlap: {courseA.Overlaps(courseB)}");
Console.WriteLine($"'both' is a subset of B: {both.IsSubsetOf(courseB)}");

string[] visits = { "home", "shop", "home", "blog", "shop", "home" };
var distinctPages = new HashSet<string>(visits);
Console.WriteLine($"{visits.Length} visits, {distinctPages.Count} distinct pages");

static string Sorted(HashSet<string> set)
{
    var list = new List<string>(set);
    list.Sort(StringComparer.Ordinal);
    return string.Join(", ", list);
}''',
                            "output": r'''Adding ben again: False, count: 4
Is eli in course A? False
In both courses: chen, dara
In either course: ana, ben, chen, dara, eli
Only in course A: ana, ben
Courses overlap: True
'both' is a subset of B: True
6 visits, 3 distinct pages''',
                            "explain": r'''- `Add` returns `false` for a value already in the set; the count stays 4.
- Each set operation is applied to a **copy**, so `courseA` itself is never changed.
- The helper `Sorted` is a *local function* (declared after the top-level statements); it sorts the elements
  because a set has no guaranteed order.
- Building a `HashSet` from an array is the simplest way to remove duplicates.''',
                        },
                        {
                            "name": "A service queue and a navigation stack",
                            "source": r'''var orders = new Queue<string>();
orders.Enqueue("Order 1: latte");
orders.Enqueue("Order 2: espresso");
orders.Enqueue("Order 3: tea");

Console.WriteLine($"Waiting: {orders.Count}, next: {orders.Peek()}");
while (orders.Count > 0)
{
    Console.WriteLine($"Serving {orders.Dequeue()}");
}
if (!orders.TryDequeue(out string? nextOrder))
{
    Console.WriteLine("No more orders.");
}

var history = new Stack<string>();
history.Push("home");
history.Push("products");
history.Push("product/42");
Console.WriteLine($"Current page: {history.Peek()}");

string left = history.Pop();
Console.WriteLine($"Back pressed: left {left}, now on {history.Peek()}");

history.Push("cart");
Console.WriteLine("History, newest first: " + string.Join(" <- ", history));''',
                            "output": r'''Waiting: 3, next: Order 1: latte
Serving Order 1: latte
Serving Order 2: espresso
Serving Order 3: tea
No more orders.
Current page: product/42
Back pressed: left product/42, now on products
History, newest first: cart <- products <- home''',
                            "explain": r'''- The queue returns orders in the order they were added (FIFO).
- `TryDequeue` on the empty queue returns `false` instead of throwing; `nextOrder` is then `null`.
- The stack returns the most recent page first (LIFO); `Pop` removes it, `Peek` only looks.
- `string.Join` enumerates the stack from top to bottom.''',
                        },
                        {
                            "name": "Collection expressions and the spread element",
                            "source": r'''int[] firstWeek = [3, 5, 2];
int[] secondWeek = [4, 6];
int[] all = [.. firstWeek, .. secondWeek, 1];
List<string> colours = ["red", "green"];
colours.Add("blue");
HashSet<int> unique = [1, 2, 2, 3, 3, 3];
int[] empty = [];

Console.WriteLine($"all: {string.Join(", ", all)} (length {all.Length})");
Console.WriteLine($"colours: {string.Join(", ", colours)}");
Console.WriteLine($"unique count: {unique.Count}");
Console.WriteLine($"empty length: {empty.Length}");

var stock = new Dictionary<string, int> { { "apples", 10 }, { "pears", 4 } };
stock["plums"] = 7;
int totalFruit = 0;
foreach (int amount in stock.Values)
{
    totalFruit += amount;
}
Console.WriteLine($"fruit kinds: {stock.Count}, total pieces: {totalFruit}");''',
                            "output": r'''all: 3, 5, 2, 4, 6, 1 (length 6)
colours: red, green, blue
unique count: 3
empty length: 0
fruit kinds: 3, total pieces: 21''',
                            "explain": r'''- The same `[...]` syntax creates an array, a list and a set; the declared type decides which.
- `..firstWeek` spreads (copies) all elements of `firstWeek` into the new array.
- The set ignores the repeated values, so it has 3 elements.
- The dictionary uses the older collection-initializer syntax `{ key, value }`; `Values` enumerates the values.''',
                        },
                    ],
                    "after": r'''## Common mistakes

- **Expecting a `HashSet<T>` to keep insertion order or support `set[0]`.** It has neither.
- **Calling `Dequeue`/`Pop` on an empty collection.** It throws `InvalidOperationException`; check `Count` or use
  `TryDequeue`/`TryPop`.
- **Forgetting that `IntersectWith` and friends modify the set** they are called on.
- **Using a `List<T>` and `Contains` for thousands of membership checks.** Use a `HashSet<T>`.
- **Using `Insert(0, x)` / `RemoveAt(0)` on a large list as a queue.** Use `Queue<T>`.

## Key points

- `HashSet<T>`: uniqueness, fast `Contains`, union/intersection/difference.
- `Queue<T>` is FIFO (`Enqueue`/`Dequeue`), `Stack<T>` is LIFO (`Push`/`Pop`).
- Collection expressions `[a, b, ..other]` create arrays, lists and sets with one syntax.
- Choose the collection by how you access the data: by position, by key, by membership or by arrival order.
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.hashset-1", "HashSet<T> class (.NET API reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/standard/collections/selecting-a-collection-class", "Selecting a collection class (.NET documentation, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/collection-expressions", "Collection expressions (C# language reference, Microsoft Learn)"),
                    ],
                },
            ],
        },
        {
            "title": "Practice",
            "description": "Graded exercises on arrays and collections.",
            "lessons": [
                {
                    "title": "Hands-on Exercises: Arrays and Collections",
                    "minutes": 60,
                    "body": r'''## Learning objectives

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
''',
                    "code": [
                        {
                            "name": "Solution 1: temperature statistics",
                            "source": r'''int[] temperatures = { 12, 17, 9, 21, 15 };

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
Console.WriteLine($"Average: {average:F1}");''',
                            "output": r'''Highest: 21
Lowest: 9
Average: 14.8''',
                            "explain": r'''- Starting `highest` and `lowest` at the first element (not at 0) makes the code correct for negative values too.
- The sum is 74; 74 / 5 = 14.8.''',
                        },
                        {
                            "name": "Solution 2: distinct tags in order",
                            "source": r'''string[] tags = { "csharp", "dotnet", "csharp", "linq", "dotnet", "async" };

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
Console.WriteLine($"{tags.Length - distinct.Count} duplicates removed");''',
                            "output": r'''csharp, dotnet, linq, async
2 duplicates removed''',
                            "explain": r'''- `seen.Add(tag)` returns `true` only the first time a tag appears, so the list receives each tag once, in order of
  first appearance.
- The set gives fast membership checks; the list keeps the order.''',
                        },
                        {
                            "name": "Solution 3: balanced brackets with a stack",
                            "source": r'''string[] tests = { "(a[b]{c})", "(]", "((", "x = {1, [2, 3]}", "" };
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
}''',
                            "output": r'''"(a[b]{c})" -> True
"(]" -> False
"((" -> False
"x = {1, [2, 3]}" -> True
"" -> True''',
                            "explain": r'''- Every opening bracket is pushed; a closing bracket must match the most recent unclosed one, which is exactly the
  top of the stack (LIFO).
- A closing bracket with an empty stack, or a mismatched pair, means unbalanced.
- At the end, any brackets still on the stack were never closed (`"(("`).
- Other characters are ignored; an empty string is balanced.''',
                        },
                        {
                            "name": "Solution 4: the two bugs fixed",
                            "source": r'''int[] values = { 4, 8, 15 };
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
Console.WriteLine($"Codes left: {string.Join(", ", codes)}");''',
                            "output": r'''Sum: 27
Removed 2 empty names: Ann, Bo
Codes left: A1, B2''',
                            "explain": r'''- Bug 1: `i <= values.Length` reaches index 3 of a 3-element array, throwing `IndexOutOfRangeException`. The loop
  condition must be `i < values.Length`.
- Bug 2: removing from a list inside `foreach` over the same list throws `InvalidOperationException`
  ("Collection was modified"). `RemoveAll` does the removal safely in one call.
- An alternative shown with `codes`: loop **backwards** with `for` and `RemoveAt`; removing an element then never
  shifts an element you have not visited yet.''',
                        },
                        {
                            "name": "Solution 5: warehouse stock check",
                            "source": r'''var stock = new Dictionary<string, int>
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
Console.WriteLine($"Total units to order: {totalUnits}");''',
                            "output": r'''Item       Stock   Min  Status
bolts        120    50  ok
nuts          30    40  REORDER
washers        0    25  OUT OF STOCK
screws        75    75  ok

Purchase orders:
- order 50 x nuts
- order 50 x washers
Total units to order: 100''',
                            "explain": r'''- Two dictionaries share the same keys; `minimum[item.Key]` looks up the matching minimum.
- The nested conditional operator picks the status; "exactly at the minimum" (screws) is still ok.
- Items to reorder are collected in a list during the loop and processed afterwards, instead of changing a
  dictionary while iterating over it.
- The dictionary is only filled and never has entries removed, so it is enumerated in insertion order here; in
  production code that must guarantee an order, sort the keys.''',
                        },
                    ],
                },
            ],
        },
        {
            "title": "Assessment",
            "description": "Knowledge check and assignment for module 5.",
            "lessons": [
                {
                    "title": "Knowledge Check: Arrays and Collections",
                    "minutes": 20,
                    "body": r'''## Learning objectives

- Check your understanding of arrays, lists, dictionaries, sets, queues, stacks and collection expressions.

Answer every question, then compare with the answer key at the end.
''',
                    "quiz": [
                        {"type": "mcq", "q": "What is printed by `int[] a = new int[3]; Console.WriteLine(a[1]);`?",
                         "options": ["Nothing; it does not compile", "0", "A random value", "null"], "answer": 1,
                         "explain": "New array elements get the default value of their type, which is 0 for int."},
                        {"type": "output", "q": "What does this print?",
                         "code": "int[] a = { 1, 2, 3 };\nint[] b = a;\nb[0] = 9;\nConsole.WriteLine(a[0] + a[^1]);",
                         "answer": "12",
                         "explain": "`b` refers to the same array as `a`, so a[0] becomes 9; a[^1] is the last element, 3; 9 + 3 = 12."},
                        {"type": "mcq", "q": "For `int[,] g = new int[3, 4];`, what is `g.Length`?",
                         "options": ["3", "4", "7", "12"], "answer": 3,
                         "explain": "Length is the total number of elements: 3 rows x 4 columns = 12. Use GetLength(0) for rows."},
                        {"type": "truefalse", "q": "Reading a key that does not exist with `dict[key]` returns the default value of the value type.",
                         "answer": False,
                         "explain": "The indexer throws KeyNotFoundException; TryGetValue is the safe way to read a key that may be missing."},
                        {"type": "multi", "q": "Which collections are good choices for fast membership tests (`Contains`) on 100,000 items?",
                         "options": ["List<T>", "HashSet<T>", "Dictionary<TKey,TValue> (keys)", "Queue<T>"], "answer": [1, 2],
                         "explain": "HashSet and dictionary keys use hashing, so lookups stay fast. List and Queue search element by element."},
                        {"type": "fill", "q": "A `Stack<T>` returns elements in ___ order (three-letter abbreviation).",
                         "answer": "LIFO (last in, first out)",
                         "explain": "Push adds on top and Pop removes from the top, so the last element added comes out first. A queue is FIFO."},
                        {"type": "debug", "q": "This code throws at run time. Why, and how do you fix it?",
                         "code": "var nums = new List<int> { 1, -2, 3, -4 };\nforeach (int n in nums)\n{\n    if (n < 0) nums.Remove(n);\n}",
                         "answer": "A list may not be modified inside a foreach over it (InvalidOperationException). Use nums.RemoveAll(n => n < 0) or a backwards for loop.",
                         "explain": "The enumerator detects the change and throws on the next step of the loop."},
                        {"type": "output", "q": "What does this print?",
                         "code": "var q = new Queue<int>();\nq.Enqueue(1); q.Enqueue(2); q.Enqueue(3);\nq.Dequeue();\nConsole.WriteLine(q.Peek() + q.Count);",
                         "answer": "4",
                         "explain": "Dequeue removes 1; Peek returns 2 and two elements remain; 2 + 2 = 4."},
                        {"type": "short", "q": "When would you choose a jagged array (`int[][]`) over a rectangular array (`int[,]`)?",
                         "answer": "When the rows have different lengths, for example the test scores of students who took different numbers of tests.",
                         "explain": "A rectangular array forces every row to the same length; a jagged array is an array of independent arrays."},
                        {"type": "mcq", "q": "What does `HashSet<int> s = [1, 2, 2, 3];` contain?",
                         "options": ["4 elements", "3 elements", "A compile error", "Only the element 2"], "answer": 1,
                         "explain": "The collection expression adds each value; the set ignores the duplicate 2, leaving 1, 2 and 3."},
                    ],
                },
                {
                    "title": "Assignment: Student Grade Book",
                    "minutes": 75,
                    "body": r'''## Learning objectives

- Combine a dictionary and lists to model real data.
- Validate input before storing it and produce a sorted, aligned report.

Read the brief and requirements, write your program, then compare it with the reference solution.
''',
                    "assignment": {
                        "title": "Student Grade Book",
                        "brief": "A tutor records test grades for several students in any order. Write a program that stores the grades in a `Dictionary<string, List<int>>`, rejects invalid grades and prints a report with each student's grades and average, the best student and the students who scored below 50 at least once.",
                        "requirements": [
                            "Write a method `AddGrade(Dictionary<string, List<int>> book, string student, int grade)` that creates the student's list on first use and appends the grade.",
                            "Reject grades outside 0-100 by printing `Rejected grade <g> for <student>` and storing nothing.",
                            "Record these grades in this order: Maya 78, Leo 45, Maya 92, Ines 88, Ines 105, Leo 67, Ines 95, Leo 58, Maya 85.",
                            "Print a header `Student`/`Grades`/`Average` and one line per student sorted by name (ordinal), with the grades comma-separated and the average with two decimals, right-aligned.",
                            "Print the student with the best average, the students with at least one grade below 50 (or `none`) and the total number of grades recorded.",
                            "Do not use LINQ; use loops, `List<T>` and `Dictionary` methods.",
                        ],
                        "rubric": [("Correct dictionary-of-lists model with AddGrade creating lists on demand", 25),
                                   ("Validation of grades with the required message", 15),
                                   ("Report sorted by name with correct averages and alignment", 25),
                                   ("Best student, below-50 list and total computed correctly", 20),
                                   ("Code quality: names, small methods, no duplicated logic", 15)],
                        "hints": [
                            "`TryGetValue(student, out List<int>? list)` tells you whether the student already has a list.",
                            "Copy `book.Keys` into a `List<string>` and sort it with `StringComparer.Ordinal`.",
                            "`{average,8:F2}` right-aligns a number in 8 characters with two decimals.",
                        ],
                        "solution": {
                            "name": "Grade book",
                            "source": r'''var grades = new Dictionary<string, List<int>>();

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
}''',
                            "output": r'''Rejected grade 105 for Ines

Student Grades         Average
Ines    88,95            91.50
Leo     45,67,58         56.67
Maya    78,92,85         85.00

Best average: Ines (91.50)
Below 50 at least once: Leo
Total grades recorded: 8''',
                            "explain": r'''- `AddGrade` validates first; the invalid 105 is reported immediately and never stored.
- `TryGetValue` returns the existing list, or `false` so the method creates and stores a new list. Because a list
  is a reference type, `list.Add(grade)` changes the list stored in the dictionary.
- Sorting a copy of the keys makes the report order predictable.
- Leo's average is 170 / 3 = 56.666..., printed as 56.67 by `F2`.''',
                        },
                    },
                },
            ],
        },
    ],
}
