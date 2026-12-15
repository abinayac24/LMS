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

#### Example: Encapsulated BankAccount with init/private-set properties and invariants

```csharp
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
```

Expected output:

```text
Withdraw 900 ok? False
Withdraw 120 ok? True
Asha: 630.00, TxCount=2
```

- `IReadOnlyList<string> Transactions => _tx;` lets callers inspect transaction history without calling `.Add()` or `.Clear()`.
