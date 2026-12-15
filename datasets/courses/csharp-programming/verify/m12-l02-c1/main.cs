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
