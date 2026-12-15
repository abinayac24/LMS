<?php
declare(strict_types=1);

class BankException extends RuntimeException {}

final class InsufficientFunds extends BankException
{
    private function __construct(string $message, public readonly float $balance, public readonly float $requested)
    {
        parent::__construct($message);
    }

    public static function forWithdrawal(float $balance, float $requested): self
    {
        return new self(sprintf('Cannot withdraw %.2f: balance is %.2f', $requested, $balance), $balance, $requested);
    }

    public function shortfall(): float { return $this->requested - $this->balance; }
}

final class AccountFrozen extends BankException {}

final class Account
{
    public function __construct(private float $balance, private bool $frozen = false) {}

    public function withdraw(float $amount): float
    {
        if ($this->frozen) { throw new AccountFrozen('Account is frozen'); }
        if ($amount <= 0) { throw new InvalidArgumentException('Amount must be positive'); }
        if ($amount > $this->balance) { throw InsufficientFunds::forWithdrawal($this->balance, $amount); }
        return $this->balance -= $amount;
    }
}

foreach ([[new Account(100), 30], [new Account(100), 250], [new Account(100, true), 10], [new Account(100), -5]] as [$acc, $amt]) {
    try {
        printf("balance after withdrawal: %.2f\n", $acc->withdraw($amt));
    } catch (InsufficientFunds $e) {
        printf("refused (short by %.2f): %s\n", $e->shortfall(), $e->getMessage());
    } catch (BankException $e) {
        echo 'bank problem: ', $e->getMessage(), "\n";
    } catch (InvalidArgumentException $e) {
        echo 'bad call: ', $e->getMessage(), "\n";
    }
}
