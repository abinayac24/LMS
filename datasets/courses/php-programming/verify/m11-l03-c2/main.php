<?php
declare(strict_types=1);

final class Money
{
    public function __construct(
        public readonly int $cents,
        public readonly string $currency = 'INR',
    ) {
        if ($cents < 0) { throw new InvalidArgumentException('Negative amount'); }
    }

    public function add(Money $other): self
    {
        if ($other->currency !== $this->currency) { throw new InvalidArgumentException('Currency mismatch'); }
        return new self($this->cents + $other->cents, $this->currency);
    }

    public function __toString(): string
    {
        return sprintf('%s %d.%02d', $this->currency, intdiv($this->cents, 100), $this->cents % 100);
    }
}

$a = new Money(1999);
$b = new Money(cents: 501);
echo $a->add($b), "\n";
try {
    $a->cents = 5;
} catch (Error $e) {
    echo $e->getMessage(), "\n";
}
try {
    $a->add(new Money(100, 'USD'));
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
