<?php
declare(strict_types=1);

interface Discount { public function apply(float $price): float; }
final class Percentage implements Discount
{
    public function __construct(private float $percent) {}
    public function apply(float $price): float { return $price * (1 - $this->percent / 100); }
}
final class FixedAmount implements Discount
{
    public function __construct(private float $amount) {}
    public function apply(float $price): float { return max(0.0, $price - $this->amount); }
}
final class NoDiscount implements Discount
{
    public function apply(float $price): float { return $price; }
}

final class Cart
{
    public function __construct(private float $subtotal, private Discount $discount = new NoDiscount()) {}
    public function total(): float { return round($this->discount->apply($this->subtotal), 2); }
}

trait HasEvents
{
    private array $events = [];
    public function record(string $event): void { $this->events[] = $event; }
    public function events(): array { return $this->events; }
}
final class Invoice { use HasEvents; }
final class Customer { use HasEvents; }

foreach ([new Percentage(15), new FixedAmount(500), new FixedAmount(5000), new NoDiscount()] as $d) {
    echo get_class($d), ': ', (new Cart(1200, $d))->total(), "\n";
}
echo (new Cart(80))->total(), "\n";
$i = new Invoice(); $i->record('created'); $i->record('paid');
$c = new Customer(); $c->record('registered');
echo implode(',', $i->events()), ' | ', implode(',', $c->events()), "\n";
