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

#### Example: Solutions 1, 2 & 5: generic Clamp<T>, BoundedStack<T> and FifoCache<TKey, TValue>

```csharp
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
```

Expected output:

```text
Ex1 int: 10, date: 03/01/2026
Push A: True, B: True, C: False
Popped: B
Popped: A
Ex5 cache has 'a': False, 'c': True (3)
```

- `where TKey : notnull` satisfies `Dictionary<TKey, TValue>`'s key constraint cleanly under `<Nullable>enable</Nullable>`.
