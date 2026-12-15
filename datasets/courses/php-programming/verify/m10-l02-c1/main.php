<?php
declare(strict_types=1);

class BankAccount
{
    private float $balance = 0.0;

    public function __construct(
        public readonly string $owner,
        private string $currency = 'EUR',
    ) {
    }

    public function deposit(float $amount): void
    {
        if ($amount <= 0) {
            throw new InvalidArgumentException('Deposit must be positive');
        }
        $this->balance += $amount;
    }

    public function withdraw(float $amount): bool
    {
        if ($amount > $this->balance) {
            return false;
        }
        $this->balance -= $amount;
        return true;
    }

    public function balance(): string
    {
        return number_format($this->balance, 2) . ' ' . $this->currency;
    }
}

$acc = new BankAccount('Asha');
$acc->deposit(100);
$acc->deposit(250.5);
echo $acc->owner, ' has ', $acc->balance(), "\n";
var_dump($acc->withdraw(500));
var_dump($acc->withdraw(50.5));
echo 'Now: ', $acc->balance(), "\n";

try {
    $acc->deposit(-5);
} catch (InvalidArgumentException $e) {
    echo 'Error: ', $e->getMessage(), "\n";
}

try {
    $acc->owner = 'Mallory';
} catch (Error $e) {
    echo 'Error: ', $e->getMessage(), "\n";
}

try {
    echo $acc->balance;
} catch (Error $e) {
    echo 'Error: ', $e->getMessage(), "\n";
}
