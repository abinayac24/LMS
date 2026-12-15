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

#### Example: Generic IRepository<T>, IComparable<T> and covariance with IEnumerable<out T>

```csharp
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
```

Expected output:

```text
Mouse: 25.00
Keyboard: 85.00
Monitor: 240.00
Animal: Rex
Animal: Luna
```

- Implementing `IComparable<Product>` lets `.Order()` sort `Product`s by `Price` automatically.
- `IReadOnlyList<out T>` is covariant, so `IReadOnlyList<Dog>` assigns cleanly to `IReadOnlyList<Animal>`.
