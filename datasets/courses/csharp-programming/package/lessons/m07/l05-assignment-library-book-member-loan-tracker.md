## Learning objectives

- design cooperating C# classes and records (`BookRecord`, `LoanEntry`, `LibraryCatalog`) with strong encapsulation,
- use `required`, `init`, `private set`, `IReadOnlyList<T>`, and `with` expressions cleanly,
- enforce checkout/return invariants and prevent duplicate ISBNs.

## Design notes and edge cases

Model `BookItem` (class with mutable `IsAvailable` via `private set` + `Checkout()`/`ReturnBook()`), `LoanReceipt` (`record` capturing member + ISBN + date), and `LibraryCatalog` exposing `IReadOnlyList<LoanReceipt> Receipts`. Test duplicate ISBN rejection, double-checkout failure, clean return, and `with`-updated receipt formatting. Guard against unknown ISBNs (`TryGetValue`), empty borrower names (`string.IsNullOrWhiteSpace`), and returning books that are already on the shelf so catalog counts remain consistent under repeated operations. Also notice how keeping `BookItem` mutable for live availability while modeling `LoanReceipt` as an immutable `record` separates changing state from historical audit logs cleanly.

## Assignment: Library catalog with classes and records

Implement `BookItem`, `LoanReceipt` (`record`), and `LibraryCatalog` in C# 12 with `private set`, `IReadOnlyList`, and invariant enforcement.

### Requirements

1. `BookItem` validates non-empty `Isbn` and `Title`, tracks `IsAvailable { get; private set; }`, and exposes `bool Checkout()` and `bool ReturnBook()`.
2. `LoanReceipt` is an immutable `record(string Isbn, string Member, bool Returned)`.
3. `LibraryCatalog` stores books and receipts privately, preventing duplicate ISBNs and exposing `IReadOnlyList<LoanReceipt> Receipts`.
4. Support `Borrow(isbn, member)` and `Return(isbn)` updating both the `BookItem` and creating an updated `LoanReceipt` via `with { Returned = true }`.
5. Print inventory status and receipt history cleanly.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| BookItem invariants & private set | 25 |
| Immutable LoanReceipt record & with | 20 |
| LibraryCatalog encapsulation & IReadOnlyList | 25 |
| Duplicate & state-transition checks | 20 |
| Clean output & zero warnings | 10 |

### Hints

- Store books in a `Dictionary<string, BookItem>(StringComparer.OrdinalIgnoreCase)` inside `LibraryCatalog` for $O(1)$ ISBN lookup.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Library catalog reference solution

```csharp
var lib = new LibraryCatalog();
Console.WriteLine($"Add 978-01: {lib.AddBook("978-01", "C# in Depth")}");
Console.WriteLine($"Add 978-02: {lib.AddBook("978-02", "CLR via C#")}");
Console.WriteLine($"Dup 978-01: {lib.AddBook("978-01", "Duplicate")}");

Console.WriteLine($"Borrow 978-01 (Asha): {lib.Borrow("978-01", "Asha")}");
Console.WriteLine($"Borrow 978-01 again: {lib.Borrow("978-01", "Bilal")}");
Console.WriteLine($"Available: {lib.AvailableCount}");

Console.WriteLine($"Return 978-01: {lib.Return("978-01")}");
Console.WriteLine($"Available after return: {lib.AvailableCount}");
foreach (var r in lib.Receipts) Console.WriteLine(r);

public record LoanReceipt(string Isbn, string Member, bool Returned);

public class BookItem
{
    public string Isbn { get; }
    public string Title { get; }
    public bool IsAvailable { get; private set; } = true;

    public BookItem(string isbn, string title)
    {
        if (string.IsNullOrWhiteSpace(isbn)) throw new ArgumentException("ISBN required");
        if (string.IsNullOrWhiteSpace(title)) throw new ArgumentException("Title required");
        Isbn = isbn.Trim();
        Title = title.Trim();
    }

    public bool Checkout()
    {
        if (!IsAvailable) return false;
        IsAvailable = false;
        return true;
    }

    public bool ReturnBook()
    {
        if (IsAvailable) return false;
        IsAvailable = true;
        return true;
    }
}

public class LibraryCatalog
{
    private readonly Dictionary<string, BookItem> _books = new(StringComparer.OrdinalIgnoreCase);
    private readonly List<LoanReceipt> _receipts = [];
    public IReadOnlyList<LoanReceipt> Receipts => _receipts;
    public int AvailableCount => _books.Values.Count(b => b.IsAvailable);

    public bool AddBook(string isbn, string title)
    {
        if (_books.ContainsKey(isbn.Trim())) return false;
        var b = new BookItem(isbn, title);
        _books[b.Isbn] = b;
        return true;
    }

    public bool Borrow(string isbn, string member)
    {
        if (!_books.TryGetValue(isbn, out var book) || !book.Checkout()) return false;
        _receipts.Add(new LoanReceipt(book.Isbn, member, false));
        return true;
    }

    public bool Return(string isbn)
    {
        if (!_books.TryGetValue(isbn, out var book) || !book.ReturnBook()) return false;
        int idx = _receipts.FindLastIndex(r => r.Isbn.Equals(book.Isbn, StringComparison.OrdinalIgnoreCase) && !r.Returned);
        if (idx >= 0) _receipts[idx] = _receipts[idx] with { Returned = true };
        return true;
    }
}
```

Expected output:

```text
Add 978-01: True
Add 978-02: True
Dup 978-01: False
Borrow 978-01 (Asha): True
Borrow 978-01 again: False
Available: 1
Return 978-01: True
Available after return: 2
LoanReceipt { Isbn = 978-01, Member = Asha, Returned = True }
```

- Uses `LoanReceipt with { Returned = true }` to update the receipt immutably when the book is returned.
