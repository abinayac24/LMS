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
