<?php
declare(strict_types=1);

final class Money
{
    public function __construct(
        public readonly int $cents,
        public readonly string $currency,
    ) {
    }

    public function add(Money $other): self
    {
        if ($other->currency !== $this->currency) {
            throw new InvalidArgumentException('Currency mismatch');
        }
        return new self($this->cents + $other->cents, $this->currency);
    }

    public function equals(Money $other): bool
    {
        return $this->cents === $other->cents && $this->currency === $other->currency;
    }

    public function __toString(): string
    {
        return sprintf('%d.%02d %s', intdiv($this->cents, 100), $this->cents % 100, $this->currency);
    }
}

$price = new Money(1999, 'USD');
$shipping = new Money(450, 'USD');
$total = $price->add($shipping);

echo "Total: $total\n";
echo 'Price unchanged: ' . $price . "\n";

$same = new Money(1999, 'USD');
var_dump($price == $same);
var_dump($price === $same);
var_dump($price->equals($same));

try {
    $price->add(new Money(100, 'EUR'));
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
