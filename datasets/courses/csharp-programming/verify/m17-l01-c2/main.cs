IProductRepository repo = new InMemoryProductRepository();
repo.Add(new ProductItem(1, "KB-01", 79m));
repo.Add(new ProductItem(2, "MS-02", 39m));
repo.Add(new ProductItem(3, "MN-03", 249m));

var under100 = repo.FindUnderPrice(100m);
Console.WriteLine("Under $100: " + string.Join(", ", under100.Select(p => $"{p.Sku}=${p.Price:F0}")));

public sealed record ProductItem(int Id, string Sku, decimal Price);

public interface IProductRepository
{
    void Add(ProductItem item);
    IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice);
}

public sealed class InMemoryProductRepository : IProductRepository
{
    private readonly List<ProductItem> _items = [];
    public void Add(ProductItem item) => _items.Add(item);
    public IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice) =>
        _items.Where(p => p.Price <= maxPrice).OrderBy(p => p.Price).ToList();
}
