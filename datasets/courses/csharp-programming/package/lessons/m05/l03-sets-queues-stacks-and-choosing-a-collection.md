## Learning objectives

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

#### Example: Set operations with HashSet<T>

```csharp
var courseA = new HashSet<string> { "ana", "ben", "chen", "dara" };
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
}
```

Expected output:

```text
Adding ben again: False, count: 4
Is eli in course A? False
In both courses: chen, dara
In either course: ana, ben, chen, dara, eli
Only in course A: ana, ben
Courses overlap: True
'both' is a subset of B: True
6 visits, 3 distinct pages
```

- `Add` returns `false` for a value already in the set; the count stays 4.
- Each set operation is applied to a **copy**, so `courseA` itself is never changed.
- The helper `Sorted` is a *local function* (declared after the top-level statements); it sorts the elements
  because a set has no guaranteed order.
- Building a `HashSet` from an array is the simplest way to remove duplicates.

#### Example: A service queue and a navigation stack

```csharp
var orders = new Queue<string>();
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
Console.WriteLine("History, newest first: " + string.Join(" <- ", history));
```

Expected output:

```text
Waiting: 3, next: Order 1: latte
Serving Order 1: latte
Serving Order 2: espresso
Serving Order 3: tea
No more orders.
Current page: product/42
Back pressed: left product/42, now on products
History, newest first: cart <- products <- home
```

- The queue returns orders in the order they were added (FIFO).
- `TryDequeue` on the empty queue returns `false` instead of throwing; `nextOrder` is then `null`.
- The stack returns the most recent page first (LIFO); `Pop` removes it, `Peek` only looks.
- `string.Join` enumerates the stack from top to bottom.

#### Example: Collection expressions and the spread element

```csharp
int[] firstWeek = [3, 5, 2];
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
Console.WriteLine($"fruit kinds: {stock.Count}, total pieces: {totalFruit}");
```

Expected output:

```text
all: 3, 5, 2, 4, 6, 1 (length 6)
colours: red, green, blue
unique count: 3
empty length: 0
fruit kinds: 3, total pieces: 21
```

- The same `[...]` syntax creates an array, a list and a set; the declared type decides which.
- `..firstWeek` spreads (copies) all elements of `firstWeek` into the new array.
- The set ignores the repeated values, so it has 3 elements.
- The dictionary uses the older collection-initializer syntax `{ key, value }`; `Values` enumerates the values.

## Common mistakes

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
