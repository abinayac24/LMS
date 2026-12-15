## Learning objectives

- Model real problems with inheritance, interfaces, traits and enums.
- Choose the right tool for each design question and explain the choice.

## Beginner

**B1.** Create `Animal` with an abstract `sound()` method, and subclasses `Dog` and `Cat`. Write a function `chorus(Animal ...$animals)` that returns all sounds joined by a space.

**B2.** Create an enum `Weekday` with cases Monday to Sunday and a method `isWeekend()`.

## Intermediate

**I1.** Define `interface Discount { public function apply(float $price): float; }` with three implementations (percentage, fixed amount, none) and a `Cart` that uses any of them.

**I2.** Write a trait `HasEvents` with `record(string $event)` and `events()` methods, and use it in two unrelated classes.

## Advanced

**A1.** Model an order workflow with a backed enum `OrderState` that knows its legal transitions, and an `Order` class that throws a `LogicException` on an illegal transition.

## Debugging exercise

```php
abstract class Base { abstract function run(): void; }
class Child extends Base { }
$c = new Child();
```

**What is wrong?** `Child` does not implement the abstract method `run()`, so PHP stops with a fatal error when the class is declared. Either implement `run()` in `Child` or make `Child` abstract as well.

## Real-world scenario: payment methods

A shop accepts card, UPI and cash on delivery. Each method calculates its own fee and has its own validation rules, but the checkout code must treat them identically. Design it with an interface and an enum of payment types.

#### Example: B1/B2 solution

```php
<?php
declare(strict_types=1);

abstract class Animal
{
    abstract public function sound(): string;
}
final class Dog extends Animal { public function sound(): string { return 'Woof'; } }
final class Cat extends Animal { public function sound(): string { return 'Meow'; } }

function chorus(Animal ...$animals): string
{
    return implode(' ', array_map(fn (Animal $a) => $a->sound(), $animals));
}

enum Weekday: int
{
    case Monday = 1; case Tuesday = 2; case Wednesday = 3; case Thursday = 4;
    case Friday = 5; case Saturday = 6; case Sunday = 7;

    public function isWeekend(): bool { return $this->value >= 6; }
}

echo chorus(new Dog(), new Cat(), new Dog()), "\n";
foreach ([Weekday::Friday, Weekday::Saturday, Weekday::Sunday] as $d) {
    echo $d->name, ': ', $d->isWeekend() ? 'weekend' : 'weekday', "\n";
}
```

Expected output:

```text
Woof Meow Woof
Friday: weekday
Saturday: weekend
Sunday: weekend
```

The variadic `Animal ...$animals` accepts any number of animals; each is called polymorphically.

#### Example: I1/I2 solution

```php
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
```

Expected output:

```text
Percentage: 1020
FixedAmount: 700
FixedAmount: 0
NoDiscount: 1200
80
created,paid | registered
```

The cart works with any `Discount`; `new NoDiscount()` is a default parameter value (`new` in initialisers, PHP 8.1). The trait gives two unrelated classes the same event list.

#### Example: A1 solution: order state machine with an enum

```php
<?php
declare(strict_types=1);

enum OrderState: string
{
    case New = 'new';
    case Paid = 'paid';
    case Packed = 'packed';
    case Shipped = 'shipped';
    case Cancelled = 'cancelled';

    /** @return list<self> */
    public function allowed(): array
    {
        return match ($this) {
            self::New => [self::Paid, self::Cancelled],
            self::Paid => [self::Packed, self::Cancelled],
            self::Packed => [self::Shipped],
            self::Shipped, self::Cancelled => [],
        };
    }

    public function canMoveTo(self $to): bool { return in_array($to, $this->allowed(), true); }
}

final class Order
{
    private array $history = [];
    public function __construct(private OrderState $state = OrderState::New) { $this->history[] = $state->value; }

    public function moveTo(OrderState $to): void
    {
        if (!$this->state->canMoveTo($to)) {
            throw new LogicException("Cannot go from {$this->state->value} to {$to->value}");
        }
        $this->state = $to;
        $this->history[] = $to->value;
    }

    public function history(): string { return implode(' > ', $this->history); }
}

$o = new Order();
$o->moveTo(OrderState::Paid);
$o->moveTo(OrderState::Packed);
try {
    $o->moveTo(OrderState::Cancelled);
} catch (LogicException $e) {
    echo $e->getMessage(), "\n";
}
$o->moveTo(OrderState::Shipped);
echo $o->history(), "\n";
```

Expected output:

```text
Cannot go from packed to cancelled
new > paid > packed > shipped
```

The legal transitions live in the enum, in one `match`. The order refuses an illegal move with a `LogicException`; an order that is packed can no longer be cancelled.

#### Example: Scenario solution: payment methods

```php
<?php
declare(strict_types=1);

enum PaymentType: string
{
    case Card = 'card';
    case Upi = 'upi';
    case Cod = 'cod';
}

interface PaymentMethod
{
    public function type(): PaymentType;
    public function fee(float $amount): float;
    public function validate(array $details): bool;
}

final class Card implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Card; }
    public function fee(float $amount): float { return round($amount * 0.02, 2); }
    public function validate(array $d): bool { return preg_match('/^\d{16}$/', $d['number'] ?? '') === 1; }
}
final class Upi implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Upi; }
    public function fee(float $amount): float { return 0.0; }
    public function validate(array $d): bool { return preg_match('/^[\w.\-]+@[\w]+$/', $d['id'] ?? '') === 1; }
}
final class Cod implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Cod; }
    public function fee(float $amount): float { return 40.0; }
    public function validate(array $d): bool { return true; }
}

function checkout(PaymentMethod $m, float $amount, array $details): string
{
    if (!$m->validate($details)) {
        return $m->type()->value . ': invalid details';
    }
    return sprintf('%s: pay %.2f (fee %.2f)', $m->type()->value, $amount + $m->fee($amount), $m->fee($amount));
}

echo checkout(new Card(), 1000, ['number' => '4111111111111111']), "\n";
echo checkout(new Card(), 1000, ['number' => '41']), "\n";
echo checkout(new Upi(), 1000, ['id' => 'asha@bank']), "\n";
echo checkout(new Cod(), 1000, []), "\n";
```

Expected output:

```text
card: pay 1020.00 (fee 20.00)
card: invalid details
upi: pay 1000.00 (fee 0.00)
cod: pay 1040.00 (fee 40.00)
```

`checkout` knows only the interface, so a new payment method needs a new class and no change to the checkout code. The enum identifies the method for storage and display.
