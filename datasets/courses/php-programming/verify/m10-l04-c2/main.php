<?php
declare(strict_types=1);

class CartItem
{
    public function __construct(
        public readonly string $name,
        public readonly int $priceCents,
        public int $qty,
    ) {
    }

    public function subtotal(): int
    {
        return $this->priceCents * $this->qty;
    }
}

class Cart
{
    /** @var array<string, CartItem> */
    private array $items = [];

    public function add(string $name, int $priceCents, int $qty = 1): void
    {
        if (isset($this->items[$name])) {
            $this->items[$name]->qty += $qty;
        } else {
            $this->items[$name] = new CartItem($name, $priceCents, $qty);
        }
    }

    public function remove(string $name): void
    {
        unset($this->items[$name]);
    }

    public function count(): int
    {
        $n = 0;
        foreach ($this->items as $item) {
            $n += $item->qty;
        }
        return $n;
    }

    public function totalCents(): int
    {
        $sum = 0;
        foreach ($this->items as $item) {
            $sum += $item->subtotal();
        }
        return $sum;
    }

    /** @return CartItem[] */
    public function items(): array
    {
        return array_values($this->items);
    }
}

function money(int $cents): string
{
    return sprintf('%d.%02d', intdiv($cents, 100), $cents % 100);
}

$cart = new Cart();
$cart->add('Notebook', 349, 2);
$cart->add('Pen', 120);
$cart->add('Stapler', 899);
$cart->add('Pen', 120, 2);
$cart->remove('Stapler');

foreach ($cart->items() as $item) {
    printf("%-10s %2d x %6s = %7s\n", $item->name, $item->qty, money($item->priceCents), money($item->subtotal()));
}
echo "Units: {$cart->count()}\n";
echo 'Total: ', money($cart->totalCents()), "\n";
