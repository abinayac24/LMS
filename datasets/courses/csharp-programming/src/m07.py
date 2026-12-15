from h import C, L, M, Q, S, links

L1 = L("Classes, Constructors and Properties", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- define C# classes with private backing fields, validated constructors, and public methods,
- use auto-implemented properties (`{ get; set; }`, `{ get; private set; }`, `{ get; init; }`) and `required` properties (C# 11),
- use C# 12 **primary constructors** (`class Wallet(string owner, decimal balance)`) concisely while enforcing invariants.

## Properties instead of manual getter/setter methods

In Java or C++, getters and setters are methods (`getBalance()`, `setBalance(v)`). In C#, **properties** look like fields to callers (`acct.Balance`) while running real validation code behind `get` and `set`:
- `public string Owner { get; }` — read-only, set only in constructor.
- `public decimal Balance { get; private set; }` — readable anywhere, mutable only by class methods (`Deposit`, `Withdraw`).
- `public string Email { get; init; }` — settable only during object initialization (`new User { Email = "a@b.test" }`), then immutable!
- `public required string Sku { get; init; }` — compiler forces callers to supply `Sku` in the object initializer.

## Real-world application and common mistakes

Domain models in ASP.NET Core, Clean Architecture entities, and financial ledgers combine private fields, primary constructors, `{ get; private set; }`, and `IReadOnlyList<T>` wrappers so state changes flow strictly through validated methods rather than arbitrary external field writes. Using `{ get; init; }` with `required` properties eliminates half-constructed DTOs at compile time.

Common mistakes:
- Exposing mutable `public List<string> Items { get; set; }` directly — external callers can call `.Clear()` or replace the list! Expose `IReadOnlyList<string>` backed by a private `List<string>` instead.
- Writing `public decimal Price { get => Price; }` inside a property body — calling `Price` inside `Price`'s own getter causes infinite recursion and `StackOverflowException`! Use a backing field `_price` or auto-property `{ get; private set; }`.
- Storing raw floating-point `double` amounts on financial entities instead of exact base-10 `decimal`.
""", code=[
    C("Encapsulated BankAccount with init/private-set properties and invariants", r"""
var acct = new BankAccount("Asha", 500m);
acct.Deposit(250m);
Console.WriteLine($"Withdraw 900 ok? {acct.Withdraw(900m)}");
Console.WriteLine($"Withdraw 120 ok? {acct.Withdraw(120m)}");
Console.WriteLine($"{acct.Owner}: {acct.Balance:F2}, TxCount={acct.Transactions.Count}");

class BankAccount
{
    private readonly List<string> _tx = [];
    public string Owner { get; }
    public decimal Balance { get; private set; }
    public IReadOnlyList<string> Transactions => _tx;

    public BankAccount(string owner, decimal initialBalance = 0m)
    {
        if (string.IsNullOrWhiteSpace(owner)) throw new ArgumentException("Owner required");
        if (initialBalance < 0m) throw new ArgumentOutOfRangeException(nameof(initialBalance));
        Owner = owner.Trim();
        Balance = initialBalance;
    }

    public bool Deposit(decimal amount)
    {
        if (amount <= 0m) return false;
        Balance += amount;
        _tx.Add($"+{amount:F2}");
        return true;
    }

    public bool Withdraw(decimal amount)
    {
        if (amount <= 0m || amount > Balance) return false;
        Balance -= amount;
        _tx.Add($"-{amount:F2}");
        return true;
    }
}
""", output=r"""
Withdraw 900 ok? False
Withdraw 120 ok? True
Asha: 630.00, TxCount=2
""", explain=r"""
- `IReadOnlyList<string> Transactions => _tx;` lets callers inspect transaction history without calling `.Add()` or `.Clear()`.
"""),
], links=links("classes", "properties"))

L2 = L("Records (`record`), Value Equality and `with` Expressions", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain reference equality (`class`) vs value-based equality (`record`),
- declare concise immutable data models with positional `record`s (`record Point(double X, double Y);`),
- create non-destructive modified copies using C# `with` expressions (`var p2 = p1 with { X = 10 };`).

## Why `record`s transformed C# data modelling

Comparing two plain `class` instances (`new Point(1, 2) == new Point(1, 2)`) returns **`false`** by default because classes compare object references! Writing `Equals`, `GetHashCode`, `==`, `!=`, and `ToString` manually for every DTO takes 40 lines of boilerplate.

A C# **`record`** generates all of that automatically based on property values:
- Positional syntax `public record Book(string Isbn, string Title, int Year);` generates `init`-only properties, a primary constructor, value equality (`==` and `Equals`), `GetHashCode`, a readable `ToString()`, and `with`-expression cloning!
- `record struct` gives value-type semantics (stack/inline allocation, zero heap allocation) with value equality too.

## Real-world application and common mistakes

API DTOs, domain events, Redux-style state snapshots, and configuration objects use `record`s everywhere because non-destructive `with` expressions fit cleanly into pure functions and immutable pipelines. Choosing between `record` (`record class`) and `class` comes down to identity vs value: an entity with changing lifecycle state (`BankAccount`, `Order`) should usually be a `class`, whereas an immutable value snapshot (`Book`, `Money`, `Address`) excels as a `record` or `readonly record struct`.

Common mistakes to watch out for:
- Putting a mutable `List<T>` inside a `record` and expecting deep collection equality — `record` equality compares the `List<T>` reference by pointer identity, not element-by-element! Keep `record` properties immutable scalars or other records.
- Forgetting that positional `record Point(int X, int Y)` parameters default to `public init` properties, whereas primary constructor parameters on a regular `class` stay private fields unless exposed explicitly.
""", code=[
    C("record value equality, ToString and non-destructive with expressions", r"""
var b1 = new Book("978-01", "CLR via C#", 2012);
var b2 = new Book("978-01", "CLR via C#", 2012);
var b3 = b1 with { Year = 2024 };

Console.WriteLine($"b1 == b2: {b1 == b2}");
Console.WriteLine($"ReferenceEquals(b1, b2): {ReferenceEquals(b1, b2)}");
Console.WriteLine(b1);
Console.WriteLine(b3);

// Class still uses reference equality by default
var p1 = new MutablePoint(1, 2);
var p2 = new MutablePoint(1, 2);
Console.WriteLine($"Class == : {p1 == p2}");

public record Book(string Isbn, string Title, int Year);
public class MutablePoint(int x, int y) { public int X { get; set; } = x; public int Y { get; set; } = y; }
""", output=r"""
b1 == b2: True
ReferenceEquals(b1, b2): False
Book { Isbn = 978-01, Title = CLR via C#, Year = 2012 }
Book { Isbn = 978-01, Title = CLR via C#, Year = 2024 }
Class == : False
""", explain=r"""
- `b1 == b2` is `true` even though `ReferenceEquals(b1, b2)` is `false`.
- `b1 with { Year = 2024 }` creates a fresh `Book` instance without mutating `b1`.
"""),
], links=links("records", "classes"))

PRACTICE = L("Practice: Classes, Properties and Records", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design invariant-enforcing classes with computed properties and protected collections,
- use `record`s and `with` expressions for clean immutable domain values,
- diagnose recursive property getter bugs and mutable exposed lists.

## Exercise 1 (beginner): `Rectangle` with computed properties

Create `Rectangle(double width, double height)` validating positive dimensions and exposing computed `Area` and `Perimeter` properties.

## Exercise 2 (intermediate): `Order` record with `with` discount

Create `public record OrderLine(string Sku, int Qty, decimal UnitPrice)` with a computed `LineTotal => Qty * UnitPrice`, and test non-destructive updates with `with`.

## Exercise 3 (intermediate): Safe encapsulated `Playlist`

Create `Playlist` keeping `#tracks` private (`List<string>`), exposing `AddTrack(string)` (rejecting blank/duplicates) and `IReadOnlyList<string> Tracks`.

## Exercise 4 (debugging): Infinite property recursion

```csharp
class User
{
    public string Name
    {
        get => Name; // BUG: calls itself recursively until StackOverflowException!
        init => Name = value;
    }
}
```

Use an auto-property `public string Name { get; init; }` or an explicit backing field `private string _name;`!

## Exercise 5 (advanced): Real-world scenario, immutable `Money` record struct

Implement `public readonly record struct Money(long Cents, string Currency)` with an `Add(Money other)` method that throws `InvalidOperationException` on currency mismatch. Modeling currency amounts as integer minor units (`long Cents`) paired with their ISO currency code prevents rounding drift and stops invalid `USD + EUR` arithmetic at the boundary.

## Walkthrough and design notes

Notice how primary constructor validation in `Rectangle(double width, double height)` runs right during property initialization (`width > 0 ? width : throw ...`), keeping constructors short without skipping safety checks. Meanwhile, `OrderLine` leverages a computed expression-bodied property `LineTotal => Qty * UnitPrice` so updating `Qty` via `with` keeps `LineTotal` automatically consistent without duplicating stored totals, and `Playlist` guards its `_tracks` collection cleanly behind `IReadOnlyList<string>`.
""", code=[
    C("Solutions 1, 2, 3 & 5: Rectangle, OrderLine, Playlist and Money record struct", r"""
var rect = new Rectangle(3.5, 4.0);
Console.WriteLine($"Ex1: Area={rect.Area:F2}, Perim={rect.Perimeter:F2}");

var l1 = new OrderLine("KB-1", 2, 75.00m);
var l2 = l1 with { Qty = 3 };
Console.WriteLine($"Ex2: l1={l1.LineTotal:F2}, l2={l2.LineTotal:F2}");

var pl = new Playlist("Focus");
pl.AddTrack("Track A");
pl.AddTrack("Track A"); // duplicate ignored
pl.AddTrack("Track B");
Console.WriteLine($"Ex3: {pl.Title} ({pl.Tracks.Count}): {string.Join(", ", pl.Tracks)}");

var m1 = new Money(1250, "USD");
var m2 = new Money(750, "USD");
Console.WriteLine($"Ex5: {m1.Add(m2)}");

public class Rectangle(double width, double height)
{
    public double Width { get; } = width > 0 ? width : throw new ArgumentOutOfRangeException(nameof(width));
    public double Height { get; } = height > 0 ? height : throw new ArgumentOutOfRangeException(nameof(height));
    public double Area => Width * Height;
    public double Perimeter => 2 * (Width + Height);
}

public record OrderLine(string Sku, int Qty, decimal UnitPrice)
{
    public decimal LineTotal => Qty * UnitPrice;
}

public class Playlist(string title)
{
    private readonly List<string> _tracks = [];
    public string Title { get; } = title;
    public IReadOnlyList<string> Tracks => _tracks;
    public bool AddTrack(string name)
    {
        if (string.IsNullOrWhiteSpace(name) || _tracks.Contains(name, StringComparer.OrdinalIgnoreCase)) return false;
        _tracks.Add(name.Trim());
        return true;
    }
}

public readonly record struct Money(long Cents, string Currency)
{
    public Money Add(Money other)
        => Currency == other.Currency
            ? new Money(Cents + other.Cents, Currency)
            : throw new InvalidOperationException($"Currency mismatch: {Currency} vs {other.Currency}");
    public override string ToString() => $"{Currency} {Cents / 100m:F2}";
}
""", output=r"""
Ex1: Area=14.00, Perim=15.00
Ex2: l1=150.00, l2=225.00
Ex3: Focus (2): Track A, Track B
Ex5: USD 20.00
""", explain=r"""
- `readonly record struct Money` lives on the stack (zero heap allocation) while still providing value equality and `ToString()` formatting.
"""),
])

QUIZ = L("Quiz: Classes, Properties and Records", 20, r"""
## Learning objectives

- test your understanding of C# properties (`init`, `required`, `private set`), encapsulation, and `record` value equality.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What does the `init;` accessor on a property permit?", 1,
      "An `init` property can be assigned in the constructor or object initializer (`new User { Email = ... }`) and becomes read-only afterwards.",
      options=["Mutation anywhere inside the assembly", "Assignment only during construction / object initialization", "Lazy computation on every read", "Automatic serialization skipping"]),
    Q("truefalse", "Comparing two instances of a C# `record` with identical property values using `==` evaluates to `true`.", True,
      "`record` types override `Equals`, `GetHashCode`, `==`, and `!=` to compare values rather than object references."),
    Q("fill", "Which C# keyword creates a non-destructive copy of a `record` with one or more properties changed (`user ______ { Role = \"Admin\" }`)?", "with",
      "The `with` expression clones the record and applies the specified `init` updates."),
    Q("mcq", "Why should a class return `IReadOnlyList<T>` instead of `List<T>` from a public collection property?", 2,
      "Exposing `List<T>` lets external callers call `.Add()` or `.Clear()`, bypassing class validation; `IReadOnlyList<T>` allows indexing/counting without mutation.",
      options=["IReadOnlyList is faster to sort", "List<T> cannot be used in foreach", "IReadOnlyList prevents callers from mutating internal collection state directly", "List<T> is deprecated in .NET 8"]),
    Q("debug", "What happens when a property writes `public int Age { get => Age; set => Age = value; }`?",
      "Accessing `Age` inside its own `get`/`set` causes infinite recursion and crashes with `StackOverflowException`. Use `{ get; set; }` or a private `_age` field.",
      "Never reference the property's own name inside its own getter or setter."),
    Q("mcq", "Which C# 11 modifier forces callers using an object initializer to assign a property at compile time?", 0,
      "`required` tells the compiler to reject `new Item()` if `Name` was not initialized.",
      options=["required", "readonly", "const", "sealed"]),
    Q("short", "When is `readonly record struct` preferable to a `record` class?",
      "For small, short-lived, immutable value types (like `Money`, `Point`, `DateRange`) where stack/inline allocation avoids heap GC pressure.",
      "Avoid large mutable structs because structs are copied by value on assignment."),
])

ASSIGN = L("Assignment: Library Book & Member Loan Tracker", 55, r"""
## Learning objectives

- design cooperating C# classes and records (`BookRecord`, `LoanEntry`, `LibraryCatalog`) with strong encapsulation,
- use `required`, `init`, `private set`, `IReadOnlyList<T>`, and `with` expressions cleanly,
- enforce checkout/return invariants and prevent duplicate ISBNs.

## Design notes and edge cases

Model `BookItem` (class with mutable `IsAvailable` via `private set` + `Checkout()`/`ReturnBook()`), `LoanReceipt` (`record` capturing member + ISBN + date), and `LibraryCatalog` exposing `IReadOnlyList<LoanReceipt> Receipts`. Test duplicate ISBN rejection, double-checkout failure, clean return, and `with`-updated receipt formatting. Guard against unknown ISBNs (`TryGetValue`), empty borrower names (`string.IsNullOrWhiteSpace`), and returning books that are already on the shelf so catalog counts remain consistent under repeated operations. Also notice how keeping `BookItem` mutable for live availability while modeling `LoanReceipt` as an immutable `record` separates changing state from historical audit logs cleanly.
""", assignment={
    "title": "Library catalog with classes and records",
    "brief": "Implement `BookItem`, `LoanReceipt` (`record`), and `LibraryCatalog` in C# 12 with `private set`, `IReadOnlyList`, and invariant enforcement.",
    "requirements": [
        "`BookItem` validates non-empty `Isbn` and `Title`, tracks `IsAvailable { get; private set; }`, and exposes `bool Checkout()` and `bool ReturnBook()`.",
        "`LoanReceipt` is an immutable `record(string Isbn, string Member, bool Returned)`.",
        "`LibraryCatalog` stores books and receipts privately, preventing duplicate ISBNs and exposing `IReadOnlyList<LoanReceipt> Receipts`.",
        "Support `Borrow(isbn, member)` and `Return(isbn)` updating both the `BookItem` and creating an updated `LoanReceipt` via `with { Returned = true }`.",
        "Print inventory status and receipt history cleanly.",
    ],
    "rubric": [("BookItem invariants & private set", 25), ("Immutable LoanReceipt record & with", 20),
               ("LibraryCatalog encapsulation & IReadOnlyList", 25), ("Duplicate & state-transition checks", 20),
               ("Clean output & zero warnings", 10)],
    "hints": ["Store books in a `Dictionary<string, BookItem>(StringComparer.OrdinalIgnoreCase)` inside `LibraryCatalog` for $O(1)$ ISBN lookup."],
    "solution": C("Library catalog reference solution", r"""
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
""", output=r"""
Add 978-01: True
Add 978-02: True
Dup 978-01: False
Borrow 978-01 (Asha): True
Borrow 978-01 again: False
Available: 1
Return 978-01: True
Available after return: 2
LoanReceipt { Isbn = 978-01, Member = Asha, Returned = True }
""", explain=r"""
- Uses `LoanReceipt with { Returned = true }` to update the receipt immutably when the book is returned.
"""),
})

MODULE = M("Object-Oriented Programming: Classes, Properties and Records", "Classes, constructors, properties (init/required/private set), encapsulation, records and with expressions.", [
    S("Concepts", "Classes, properties and records.", [L1, L2]),
    S("Practice", "Exercises on OOP and records.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 7.", [QUIZ, ASSIGN]),
])
