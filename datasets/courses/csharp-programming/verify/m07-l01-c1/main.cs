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
