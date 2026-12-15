from h import C, L, M, Q, S, links

L1 = L("Generic Classes, Generic Methods and Constraints (`where`)", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write type-safe generic classes (`Box<T>`, `Result<T>`) and generic methods (`Swap<T>`) without boxing or `object` casts,
- constrain generic type parameters with `where T : ...` (`notnull`, `struct`, `class`, `new()`, `IComparable<T>`),
- return `default(T)` / `default` cleanly for generic fallback scenarios.

## Why generics beat `object`

Before generics, containers stored `object`: putting an `int` into an `ArrayList` **boxed** it onto the heap and retrieving it required an unsafe `(int)` cast. With `List<int>` or a custom `Stack<T>`, the .NET JIT generates specialized machine code — **type safety at compile time** AND **zero boxing overhead** for value types!

## Constraining `T` with `where`

Inside an unconstrained `T`, you can only use `System.Object` members (`ToString`, `Equals`). Add `where` constraints to unlock capabilities safely:

| Constraint | Meaning | Unlocks |
|---|---|---|
| `where T : IComparable<T>` | Type supports ordering | `a.CompareTo(b) < 0` inside generic `Min`/`Sort` |
| `where T : IEquatable<T>` | Type supports typed `Equals(T)` | Fast equality without boxing |
| `where T : class` / `struct` | Reference type / Value type | `T?` nullable semantics |
| `where T : new()` | Has parameterless constructor | `new T()` factory creation |
| `where T : notnull` | Non-nullable key/value | Required by `Dictionary<TKey, TValue>` keys |

## Real-world application and common mistakes

Every built-in .NET collection (`List<T>`, `Dictionary<K, V>`, `Queue<T>`, `Channel<T>`), API response envelope (`Result<T>`), and serialization helper builds on constrained generics so compilers enforce types early without heap-boxing value types (`int`, `decimal`, `DateTime`).

Common mistakes to watch out for:
- Comparing unconstrained `T a == T b` with `==` (not allowed for generic `T`); use `EqualityComparer<T>.Default.Equals(a, b)` instead, which handles both nulls and value types cleanly without boxing!
- Forgetting `where T : IComparable<T>` when writing generic min, max, clamp, or binary-search helpers.
- Placing unnecessary `where T : new()` or `where T : class` constraints that prevent callers from reusing your utility with `record struct` or primitive types.
""", code=[
    C("Generic Result<T>, constrained MaxOf<T> and EqualityComparer<T>", r"""
Console.WriteLine($"Max(3, 9) = {MaxOf(3, 9)}, Max(\"pear\", \"apple\") = {MaxOf("pear", "apple")}");
Console.WriteLine($"Index of 20: {IndexOf([10, 20, 30], 20)}");

var ok = Result<int>.Ok(42);
var err = Result<int>.Fail("not found");
Console.WriteLine($"ok={ok.IsSuccess}:{ok.Value}, err={err.IsSuccess}:{err.Error}");

static T MaxOf<T>(T a, T b) where T : IComparable<T>
    => a.CompareTo(b) >= 0 ? a : b;

static int IndexOf<T>(IReadOnlyList<T> items, T target)
{
    var cmp = EqualityComparer<T>.Default;
    for (int i = 0; i < items.Count; i++)
    {
        if (cmp.Equals(items[i], target)) return i;
    }
    return -1;
}

public sealed class Result<T>
{
    public bool IsSuccess { get; }
    public T? Value { get; }
    public string? Error { get; }
    private Result(bool ok, T? val, string? err) { IsSuccess = ok; Value = val; Error = err; }
    public static Result<T> Ok(T value) => new(true, value, null);
    public static Result<T> Fail(string error) => new(false, default, error);
}
""", output=r"""
Max(3, 9) = 9, Max("pear", "apple") = pear
Index of 20: 1
ok=True:42, err=False:not found
""", explain=r"""
- `EqualityComparer<T>.Default` handles both `null` reference types and value types (`int`, `struct`) with zero boxing.
- `where T : IComparable<T>` lets `MaxOf<T>` compare `int`, `double`, `string`, and `DateOnly` alike.
"""),
], links=links("generics", "constraints"))

L2 = L("Generic Interfaces, `IComparable<T>` and Variance (`out` / `in`)", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- implement standard generic interfaces (`IComparable<T>`, `IEquatable<T>`, `IRepository<T>`) on custom types,
- explain **covariance (`out T`)** and **contravariance (`in T`)** on generic interfaces like `IEnumerable<out T>` and `IComparer<in T>`,
- build type-safe generic repositories and caches cleanly.

## Covariance (`out`) and Contravariance (`in`)

Suppose `Dog` inherits from `Animal`:
- Why does `IEnumerable<Animal> animals = new List<Dog>();` compile? Because `IEnumerable<out T>` marks `T` as **`out` (covariant)** — it only *outputs* `T` values, so a sequence of `Dog`s can safely be read as `Animal`s!
- Conversely, why does `List<Dog>` accept an `IComparer<Animal>`? Because `IComparer<in T>` marks `T` as **`in` (contravariant)** — a comparer that knows how to compare any `Animal` can certainly compare two `Dog`s!
- `List<T>` itself is **invariant** (neither `in` nor `out`) because you both read AND write `T`: treating `List<Dog>` as `List<Animal>` would let someone insert a `Cat` into a list of dogs!

## Real-world application and common mistakes

Generic `IRepository<TEntity, TKey>`, `IReadOnlyRepository<out T>`, and `Result<T>` abstractions power clean .NET backend layers, keeping data access swappable in tests while retaining static type safety. Implementing `IComparable<Product>` cleanly enables `.Order()`, `Array.Sort()`, and sorted sets to rank domain objects consistently without ad-hoc lambda comparers scattered across callers.

Common mistakes to avoid:
- Assuming `List<Derived>` is assignable to `List<Base>` — because `List<T>` is invariant (`Add` + `get`), always accept `IReadOnlyList<Base>` or `IEnumerable<Base>` when a method only reads items!
- Returning `0` unconditionally or forgetting `other is null` in `CompareTo(Product? other)`, causing inconsistent sorting when nullable references appear.
- Confusing `IEquatable<T>` (fast typed equality) with `IComparable<T>` (sort ordering).
""", code=[
    C("Generic IRepository<T>, IComparable<T> and covariance with IEnumerable<out T>", r"""
var repo = new InMemoryRepo<int, Product>();
repo.Save(1, new Product("Keyboard", 85m));
repo.Save(2, new Product("Mouse", 25m));
repo.Save(3, new Product("Monitor", 240m));

var sorted = repo.All().Order().ToList();
foreach (var p in sorted) Console.WriteLine($"{p.Name}: {p.Price:F2}");

// Covariance: IReadOnlyList<out T> accepts List<Dog> as IReadOnlyList<Animal>
IReadOnlyList<Dog> dogs = [new Dog("Rex"), new Dog("Luna")];
IReadOnlyList<Animal> animals = dogs;
foreach (Animal a in animals) Console.WriteLine($"Animal: {a.Name}");

public interface IRepository<TKey, TValue> where TKey : notnull
{
    void Save(TKey id, TValue item);
    TValue? Find(TKey id);
    IEnumerable<TValue> All();
}

public sealed class InMemoryRepo<TKey, TValue> : IRepository<TKey, TValue> where TKey : notnull
{
    private readonly Dictionary<TKey, TValue> _store = [];
    public void Save(TKey id, TValue item) => _store[id] = item;
    public TValue? Find(TKey id) => _store.GetValueOrDefault(id);
    public IEnumerable<TValue> All() => _store.Values;
}

public sealed record Product(string Name, decimal Price) : IComparable<Product>
{
    public int CompareTo(Product? other) => other is null ? 1 : Price.CompareTo(other.Price);
}

public class Animal(string name) { public string Name { get; } = name; }
public sealed class Dog(string name) : Animal(name);
""", output=r"""
Mouse: 25.00
Keyboard: 85.00
Monitor: 240.00
Animal: Rex
Animal: Luna
""", explain=r"""
- Implementing `IComparable<Product>` lets `.Order()` sort `Product`s by `Price` automatically.
- `IReadOnlyList<out T>` is covariant, so `IReadOnlyList<Dog>` assigns cleanly to `IReadOnlyList<Animal>`.
"""),
], links=links("generics", "constraints"))

PRACTICE = L("Practice: Generics and Constraints", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write constrained generic algorithms (`Clamp<T>`, `MinMax<T>`, `GroupCount<TKey>`),
- implement generic collections (`BoundedStack<T>`) with clean boundary checks,
- diagnose unconstrained `==` errors and `List<Base>` invariance errors.

## Exercise 1 (beginner): Generic `Clamp<T>`

Write `T Clamp<T>(T val, T min, T max) where T : IComparable<T>` and test it on `int`, `double`, and `DateOnly`.

## Exercise 2 (intermediate): Generic `BoundedStack<T>`

Build `BoundedStack<T>(int capacity)` supporting `bool TryPush(T item)`, `bool TryPop(out T? item)`, and `Count`.

## Exercise 3 (intermediate): Generic frequency counter `CountBy<TItem, TKey>`

Write `Dictionary<TKey, int> CountBy<TItem, TKey>(IEnumerable<TItem> items, Func<TItem, TKey> keySelector) where TKey : notnull`.

## Exercise 4 (debugging): Covariance error on `List<T>`

```csharp
List<string> names = ["Ana", "Ben"];
// List<object> objs = names; // Compile error CS0029: List<T> is invariant!
```

Change the parameter or variable type to `IReadOnlyList<object>` or `IEnumerable<object>` (which are covariant with `out T`) whenever the consumer only reads items.

## Exercise 5 (advanced): Real-world scenario, generic `Cache<TKey, TValue>` with max size

Implement a generic cache using `Dictionary<TKey, TValue>` + `Queue<TKey>` FIFO eviction when `Count == capacity`. Constraining `where TKey : notnull` lets `Dictionary<TKey, TValue>` store keys safely without triggering nullability warnings on lookups.

## Walkthrough and engineering takeaways

- In Exercise 1, constraining `where T : IComparable<T>` lets `Clamp<T>` work identically for `int`, `double`, and `DateOnly` without writing separate overloads.
- In Exercise 2 (`BoundedStack<T>`), storing `new List<T>(capacity)` pre-allocates the exact backing capacity upfront and avoids reallocations as items grow.
- In Exercise 4, remembering covariance (`IEnumerable<out T>`) vs invariance (`List<T>`) resolves compiler error `CS0029` immediately whenever a collection is passed down a read-only consumer interface cleanly.
""", code=[
    C("Solutions 1, 2 & 5: generic Clamp<T>, BoundedStack<T> and FifoCache<TKey, TValue>", r"""
Console.WriteLine($"Ex1 int: {Clamp(15, 0, 10)}, date: {Clamp(new DateOnly(2026, 1, 1), new DateOnly(2026, 3, 1), new DateOnly(2026, 12, 31))}");

var st = new BoundedStack<string>(2);
Console.WriteLine($"Push A: {st.TryPush("A")}, B: {st.TryPush("B")}, C: {st.TryPush("C")}");
while (st.TryPop(out string? top)) Console.WriteLine($"Popped: {top}");

var cache = new FifoCache<string, int>(2);
cache.Set("a", 1);
cache.Set("b", 2);
cache.Set("c", 3); // evicts "a"
Console.WriteLine($"Ex5 cache has 'a': {cache.TryGet("a", out _)}, 'c': {cache.TryGet("c", out int cv)} ({cv})");

static T Clamp<T>(T val, T min, T max) where T : IComparable<T>
    => val.CompareTo(min) < 0 ? min : (val.CompareTo(max) > 0 ? max : val);

public sealed class BoundedStack<T>(int capacity)
{
    private readonly List<T> _items = new(capacity);
    public bool TryPush(T item)
    {
        if (_items.Count >= capacity) return false;
        _items.Add(item);
        return true;
    }
    public bool TryPop(out T? item)
    {
        if (_items.Count == 0) { item = default; return false; }
        item = _items[^1];
        _items.RemoveAt(_items.Count - 1);
        return true;
    }
}

public sealed class FifoCache<TKey, TValue>(int capacity) where TKey : notnull
{
    private readonly Dictionary<TKey, TValue> _map = [];
    private readonly Queue<TKey> _order = [];
    public void Set(TKey key, TValue val)
    {
        if (!_map.ContainsKey(key))
        {
            if (_map.Count >= capacity) _map.Remove(_order.Dequeue());
            _order.Enqueue(key);
        }
        _map[key] = val;
    }
    public bool TryGet(TKey key, out TValue? val) => _map.TryGetValue(key, out val);
}
""", output=r"""
Ex1 int: 10, date: 03/01/2026
Push A: True, B: True, C: False
Popped: B
Popped: A
Ex5 cache has 'a': False, 'c': True (3)
""", explain=r"""
- `where TKey : notnull` satisfies `Dictionary<TKey, TValue>`'s key constraint cleanly under `<Nullable>enable</Nullable>`.
"""),
])

QUIZ = L("Quiz: Generics and Constraints", 20, r"""
## Learning objectives

- test your understanding of generic classes/methods, `where` constraints, `EqualityComparer<T>.Default`, and covariance/contravariance.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Which constraint must you add to `T` in `static T Min<T>(T a, T b)` so `a.CompareTo(b)` compiles?", 1,
      "`where T : IComparable<T>` guarantees `T` implements `CompareTo(T)`.",
      options=["where T : class", "where T : IComparable<T>", "where T : new()", "where T : notnull"]),
    Q("truefalse", "`List<Dog>` can be assigned directly to `List<Animal>` in C# because `Dog` inherits from `Animal`.", False,
      "`List<T>` is invariant (readable AND writable); assign `List<Dog>` to `IEnumerable<Animal>` or `IReadOnlyList<Animal>` instead."),
    Q("fill", "To compare two arbitrary generic values `a` and `b` for equality without boxing value types, use `______<T>.Default.Equals(a, b)`.", "EqualityComparer",
      "`EqualityComparer<T>.Default` handles both reference and value types safely."),
    Q("mcq", "What does the `out` keyword mean in `public interface IEnumerable<out T>`?", 0,
      "`out` marks `T` as covariant (output-only), allowing `IEnumerable<Derived>` to be used where `IEnumerable<Base>` is expected.",
      options=["T is covariant (used only in output/return positions)", "T is passed by reference", "T must be a struct", "T is contravariant"]),
    Q("debug", "Why does `public class Repo<T> { private Dictionary<T, string> _d = []; }` emit a nullability warning without a constraint?",
      "`Dictionary<TKey, TValue>` requires `TKey : notnull`; add `where T : notnull` on `Repo<T>`.",
      "`notnull` ensures keys cannot be nullable types."),
    Q("truefalse", "Generic value-type collections like `List<int>` avoid boxing `int`s onto the heap.", True,
      "Unlike `ArrayList`, `List<int>` stores `int`s directly in a contiguous `int[]` array."),
    Q("short", "When is `where T : new()` needed on a generic factory class?",
      "Whenever the generic code needs to instantiate `new T()` using a public parameterless constructor.",
      "Without `where T : new()`, `new T()` fails to compile."),
])

ASSIGN = L("Assignment: Generic RingQueue<T> & Event-Sourced Cache", 55, r"""
## Learning objectives

- build a constrained generic `RingQueue<T>` (`IEquatable<T>` / `IReadOnlyList`) and a generic `Repository<TKey, TEntity>` with `where TKey : notnull`,
- implement deterministic wrap-around indexing, `TryEnqueue`/`TryDequeue`, and sequence equality,
- verify generic type reuse across both value types (`int`) and reference types (`string`).

## Design notes and edge cases

Implement `RingQueue<T>(int capacity)` backed by `T[]` with `head`, `tail`, `count` wrap-around indices. Support `bool TryEnqueue(T item)`, `bool TryDequeue(out T? item)`, `T this[int index]` (checking bounds `0 <= index < Count`), `bool SequenceEquals(RingQueue<T> other)` using `EqualityComparer<T>.Default`, and `IEnumerable<T>` iteration (`GetEnumerator`) so LINQ methods work seamlessly on your custom queue!
""", assignment={
    "title": "Generic RingQueue<T> collection",
    "brief": "Implement a generic `RingQueue<T> : IEnumerable<T>` in C# 12 with wrap-around storage, indexer, `SequenceEquals`, and tests on `int` and `string`.",
    "requirements": [
        "`RingQueue<T>(int capacity)` validates `capacity > 0` via `ArgumentOutOfRangeException.ThrowIfNegativeOrZero`.",
        "Implement `TryEnqueue(T)` (false when full), `TryDequeue(out T?)` (false when empty), `Count`, and `IsFull`.",
        "Implement indexer `this[int index]` throwing `ArgumentOutOfRangeException` if `index < 0 || index >= Count`.",
        "Implement `IEnumerable<T>` (`GetEnumerator`) yielding elements in FIFO order so `string.Join` and LINQ work on `RingQueue<T>`.",
        "Implement `bool SequenceEquals(RingQueue<T> other)` using `EqualityComparer<T>.Default` and test wrapped queues.",
    ],
    "rubric": [("Generic RingQueue<T> wrap-around buffer", 30), ("Safe TryEnqueue/TryDequeue & indexer bounds", 25),
               ("IEnumerable<T> iterator implementation", 20), ("SequenceEquals across wrapped buffers", 15),
               ("Tests on both int & string", 10)],
    "hints": ["Use `yield return _buf[(_head + i) % _buf.Length];` inside `GetEnumerator()` for a clean 4-line iterator!"],
    "solution": C("Generic RingQueue reference solution", r"""
using System.Collections;

var q1 = new RingQueue<int>(4);
foreach (int x in new[] { 1, 2, 3, 4 }) Console.WriteLine($"Enqueue {x}: {q1.TryEnqueue(x)}");
Console.WriteLine($"Enqueue 5 (full): {q1.TryEnqueue(5)}");
q1.TryDequeue(out int d1);
q1.TryDequeue(out int d2);
q1.TryEnqueue(5);
q1.TryEnqueue(6);

var q2 = new RingQueue<int>(4);
foreach (int x in new[] { 3, 4, 5, 6 }) q2.TryEnqueue(x);
Console.WriteLine($"q1=[{string.Join(", ", q1)}], q2=[{string.Join(", ", q2)}], equal={q1.SequenceEquals(q2)}");

var jobs = new RingQueue<string>(3);
jobs.TryEnqueue("build");
jobs.TryEnqueue("test");
Console.WriteLine($"jobs[0]={jobs[0]}, count={jobs.Count}");

public sealed class RingQueue<T> : IEnumerable<T>
{
    private readonly T[] _buf;
    private int _head, _tail;
    public int Count { get; private set; }
    public bool IsFull => Count == _buf.Length;

    public RingQueue(int capacity)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(capacity);
        _buf = new T[capacity];
    }

    public bool TryEnqueue(T item)
    {
        if (IsFull) return false;
        _buf[_tail] = item;
        _tail = (_tail + 1) % _buf.Length;
        Count++;
        return true;
    }

    public bool TryDequeue(out T? item)
    {
        if (Count == 0) { item = default; return false; }
        item = _buf[_head];
        _buf[_head] = default!;
        _head = (_head + 1) % _buf.Length;
        Count--;
        return true;
    }

    public T this[int index]
    {
        get
        {
            if (index < 0 || index >= Count) throw new ArgumentOutOfRangeException(nameof(index));
            return _buf[(_head + index) % _buf.Length];
        }
    }

    public bool SequenceEquals(RingQueue<T> other)
    {
        if (Count != other.Count) return false;
        var cmp = EqualityComparer<T>.Default;
        for (int i = 0; i < Count; i++)
        {
            if (!cmp.Equals(this[i], other[i])) return false;
        }
        return true;
    }

    public IEnumerator<T> GetEnumerator()
    {
        for (int i = 0; i < Count; i++) yield return this[i];
    }
    IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
}
""", output=r"""
Enqueue 1: True
Enqueue 2: True
Enqueue 3: True
Enqueue 4: True
Enqueue 5 (full): False
q1=[3, 4, 5, 6], q2=[3, 4, 5, 6], equal=True
jobs[0]=build, count=2
""", explain=r"""
- `TryDequeue` clears `_buf[_head] = default!;` so dequeued reference-type objects are not held in memory unnecessarily.
- Implementing `IEnumerable<T>` lets `string.Join(", ", q1)` iterate `q1` directly in FIFO order.
"""),
})

MODULE = M("Generics and Constraints", "Generic classes and methods, where constraints, EqualityComparer<T>, IComparable<T> and variance (out/in).", [
    S("Concepts", "Generics, constraints and variance.", [L1, L2]),
    S("Practice", "Exercises on generic data structures.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 12.", [QUIZ, ASSIGN]),
])
