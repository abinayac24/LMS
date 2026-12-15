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
