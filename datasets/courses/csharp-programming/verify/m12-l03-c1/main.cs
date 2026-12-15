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
