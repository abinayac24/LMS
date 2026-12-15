## Learning objectives

- build a constrained generic `RingQueue<T>` (`IEquatable<T>` / `IReadOnlyList`) and a generic `Repository<TKey, TEntity>` with `where TKey : notnull`,
- implement deterministic wrap-around indexing, `TryEnqueue`/`TryDequeue`, and sequence equality,
- verify generic type reuse across both value types (`int`) and reference types (`string`).

## Design notes and edge cases

Implement `RingQueue<T>(int capacity)` backed by `T[]` with `head`, `tail`, `count` wrap-around indices. Support `bool TryEnqueue(T item)`, `bool TryDequeue(out T? item)`, `T this[int index]` (checking bounds `0 <= index < Count`), `bool SequenceEquals(RingQueue<T> other)` using `EqualityComparer<T>.Default`, and `IEnumerable<T>` iteration (`GetEnumerator`) so LINQ methods work seamlessly on your custom queue!

## Assignment: Generic RingQueue<T> collection

Implement a generic `RingQueue<T> : IEnumerable<T>` in C# 12 with wrap-around storage, indexer, `SequenceEquals`, and tests on `int` and `string`.

### Requirements

1. `RingQueue<T>(int capacity)` validates `capacity > 0` via `ArgumentOutOfRangeException.ThrowIfNegativeOrZero`.
2. Implement `TryEnqueue(T)` (false when full), `TryDequeue(out T?)` (false when empty), `Count`, and `IsFull`.
3. Implement indexer `this[int index]` throwing `ArgumentOutOfRangeException` if `index < 0 || index >= Count`.
4. Implement `IEnumerable<T>` (`GetEnumerator`) yielding elements in FIFO order so `string.Join` and LINQ work on `RingQueue<T>`.
5. Implement `bool SequenceEquals(RingQueue<T> other)` using `EqualityComparer<T>.Default` and test wrapped queues.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Generic RingQueue<T> wrap-around buffer | 30 |
| Safe TryEnqueue/TryDequeue & indexer bounds | 25 |
| IEnumerable<T> iterator implementation | 20 |
| SequenceEquals across wrapped buffers | 15 |
| Tests on both int & string | 10 |

### Hints

- Use `yield return _buf[(_head + i) % _buf.Length];` inside `GetEnumerator()` for a clean 4-line iterator!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Generic RingQueue reference solution

```csharp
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
```

Expected output:

```text
Enqueue 1: True
Enqueue 2: True
Enqueue 3: True
Enqueue 4: True
Enqueue 5 (full): False
q1=[3, 4, 5, 6], q2=[3, 4, 5, 6], equal=True
jobs[0]=build, count=2
```

- `TryDequeue` clears `_buf[_head] = default!;` so dequeued reference-type objects are not held in memory unnecessarily.
- Implementing `IEnumerable<T>` lets `string.Join(", ", q1)` iterate `q1` directly in FIFO order.
