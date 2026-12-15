## Learning objectives

- Model real things as classes with validated constructors and private state.
- Use static factories, constants and value objects.
- Find and fix typical OOP bugs.

Work through the exercises in order. Write each one as a complete script (`php main.php`), compare your output with
the expected output, and only then read the solution.

## Exercise 1 (beginner): Rectangle

Write a class `Rectangle` with two promoted readonly `float` properties `width` and `height`. The constructor must
reject values that are not greater than zero with an `InvalidArgumentException`. Add methods `area()`,
`perimeter()` and `isSquare()`. Create a 4 x 2.5 rectangle and a 3 x 3 square and print their area, perimeter and
whether they are squares; then show that `new Rectangle(0, 5)` is rejected.

## Exercise 2 (intermediate): Shopping cart

Write `CartItem` (name, unit price in cents, quantity) and `Cart`. `Cart` keeps a **private** array of items keyed by
name. `add(string $name, int $priceCents, int $qty = 1)` adds a new item or increases the quantity of an existing
one; `remove(string $name)` deletes it; `count()` returns the total number of units; `totalCents()` the total price.
Print a receipt line per item and the total formatted as `12.34`.

## Exercise 3 (advanced): Temperature value object

Write a `final class Temperature` that stores degrees Celsius in a readonly float. Provide named constructors
`fromCelsius()` and `fromFahrenheit()`, methods `celsius()`, `fahrenheit()`, `add(float $deltaC): self` (returns a
new object) and `equals(Temperature $o): bool` (equal within 0.001 degrees). Reject temperatures below absolute zero
(-273.15 C). Use a class constant for absolute zero.

## Exercise 4 (debugging): The counter that never counts

The following code should print `Visits: 3` but prints `Visits: 0` together with warnings. Find the bugs before you
read the explanation.

```php
<?php
declare(strict_types=1);

class VisitCounter
{
    private int $visits = 0;

    public function visit(): void
    {
        $visits++;
    }

    public function total(): int
    {
        return $this->$visits;
    }
}

$c = new VisitCounter();
$c->visit();
$c->visit();
$c->visit();
echo 'Visits: ' . $c->total() . "\n";
```

What is wrong:

1. `$visits++` inside `visit()` increments a **local** variable that does not exist (warning "Undefined variable"),
   not the property. It must be `$this->visits++`.
2. `$this->$visits` uses a dynamic property name taken from an (undefined) local variable. It must be
   `$this->visits`.

## Exercise 5 (real-world scenario): Library loans

A small library needs to track loans. Write `Book` (isbn, title, and a private `?string $borrowedBy`) and `Member`
(name, a `MAX_LOANS = 2` constant and a private count of current loans). `Book::lendTo(Member $m)` must refuse a book
that is already lent and a member who has reached the limit, returning a message; `Book::giveBack()` returns the book.
Simulate: Asha borrows two books, tries a third (refused), Ben tries to borrow a book Asha has (refused), Asha returns
one, Ben borrows it.

#### Example: Solution 1: Rectangle

```php
<?php
declare(strict_types=1);

class Rectangle
{
    public function __construct(
        public readonly float $width,
        public readonly float $height,
    ) {
        if ($width <= 0 || $height <= 0) {
            throw new InvalidArgumentException('Sides must be greater than zero');
        }
    }

    public function area(): float
    {
        return $this->width * $this->height;
    }

    public function perimeter(): float
    {
        return 2 * ($this->width + $this->height);
    }

    public function isSquare(): bool
    {
        return $this->width === $this->height;
    }
}

foreach ([new Rectangle(4, 2.5), new Rectangle(3, 3)] as $r) {
    printf("%gx%g: area %.2f, perimeter %.2f, square: %s\n",
        $r->width, $r->height, $r->area(), $r->perimeter(), $r->isSquare() ? 'yes' : 'no');
}

try {
    new Rectangle(0, 5);
} catch (InvalidArgumentException $e) {
    echo 'Rejected: ', $e->getMessage(), "\n";
}
```

Expected output:

```text
4x2.5: area 10.00, perimeter 13.00, square: no
3x3: area 9.00, perimeter 12.00, square: yes
Rejected: Sides must be greater than zero
```

`%g` prints a float without trailing zeros (4 and 2.5). The integer arguments `4` and `3` are widened to `float`, so
`isSquare()` compares `3.0 === 3.0`.

#### Example: Solution 2: Shopping cart

```php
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
```

Expected output:

```text
Notebook    2 x   3.49 =    6.98
Pen         3 x   1.20 =    3.60
Units: 5
Total: 10.58
```

Items are keyed by name, so adding `Pen` a second time increases the existing quantity (1 + 2 = 3). Removing the
stapler deletes its key. Prices are kept in integer cents and only formatted for display.

#### Example: Solution 3: Temperature value object

```php
<?php
declare(strict_types=1);

final class Temperature
{
    public const ABSOLUTE_ZERO_C = -273.15;

    private function __construct(public readonly float $celsius)
    {
        if ($celsius < self::ABSOLUTE_ZERO_C) {
            throw new InvalidArgumentException("Below absolute zero: $celsius C");
        }
    }

    public static function fromCelsius(float $c): self
    {
        return new self($c);
    }

    public static function fromFahrenheit(float $f): self
    {
        return new self(($f - 32) * 5 / 9);
    }

    public function celsius(): float
    {
        return $this->celsius;
    }

    public function fahrenheit(): float
    {
        return $this->celsius * 9 / 5 + 32;
    }

    public function add(float $deltaC): self
    {
        return new self($this->celsius + $deltaC);
    }

    public function equals(Temperature $o): bool
    {
        return abs($this->celsius - $o->celsius) < 0.001;
    }
}

$body = Temperature::fromFahrenheit(98.6);
printf("98.6 F = %.1f C\n", $body->celsius());
$water = Temperature::fromCelsius(100);
printf("100 C = %.1f F\n", $water->fahrenheit());
$warmer = $body->add(1.5);
printf("Fever check: %.1f C (original still %.1f C)\n", $warmer->celsius(), $body->celsius());
var_dump($body->equals(Temperature::fromCelsius(37)));

try {
    Temperature::fromCelsius(-300);
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
```

Expected output:

```text
98.6 F = 37.0 C
100 C = 212.0 F
Fever check: 38.5 C (original still 37.0 C)
bool(true)
Below absolute zero: -300 C
```

The constructor is `private`, so the only ways to create a temperature are the two named constructors. 98.6 F
converts to 36.99999... C, which `equals()` treats as 37 because it compares with a tolerance instead of `===`.
`-300` was passed as an int and widened to float; interpolating the float `-300.0` prints `-300`.

#### Example: Solution 4: The fixed visit counter

```php
<?php
declare(strict_types=1);

class VisitCounter
{
    private int $visits = 0;

    public function visit(): void
    {
        $this->visits++;
    }

    public function total(): int
    {
        return $this->visits;
    }
}

$c = new VisitCounter();
$c->visit();
$c->visit();
$c->visit();
echo 'Visits: ' . $c->total() . "\n";
```

Expected output:

```text
Visits: 3
```

Both fixes are about `$this->`: properties are always reached through the object, and the property name after `->`
has no `$`.

#### Example: Solution 5: Library loans

```php
<?php
declare(strict_types=1);

class Member
{
    public const MAX_LOANS = 2;
    private int $loans = 0;

    public function __construct(public readonly string $name)
    {
    }

    public function canBorrow(): bool
    {
        return $this->loans < self::MAX_LOANS;
    }

    public function borrowed(): void
    {
        $this->loans++;
    }

    public function returned(): void
    {
        $this->loans--;
    }
}

class Book
{
    private ?Member $borrowedBy = null;

    public function __construct(public readonly string $isbn, public readonly string $title)
    {
    }

    public function lendTo(Member $m): string
    {
        if ($this->borrowedBy !== null) {
            return "{$this->title} is already lent to {$this->borrowedBy->name}";
        }
        if (!$m->canBorrow()) {
            return "{$m->name} has reached the limit of " . Member::MAX_LOANS . ' loans';
        }
        $this->borrowedBy = $m;
        $m->borrowed();
        return "{$m->name} borrowed {$this->title}";
    }

    public function giveBack(): string
    {
        if ($this->borrowedBy === null) {
            return "{$this->title} was not lent";
        }
        $name = $this->borrowedBy->name;
        $this->borrowedBy->returned();
        $this->borrowedBy = null;
        return "$name returned {$this->title}";
    }
}

$asha = new Member('Asha');
$ben = new Member('Ben');
$dune = new Book('978-0441013593', 'Dune');
$emma = new Book('978-0141439587', 'Emma');
$ulysses = new Book('978-0199535675', 'Ulysses');

echo $dune->lendTo($asha), "\n";
echo $emma->lendTo($asha), "\n";
echo $ulysses->lendTo($asha), "\n";
echo $dune->lendTo($ben), "\n";
echo $dune->giveBack(), "\n";
echo $dune->lendTo($ben), "\n";
echo $ulysses->lendTo($asha), "\n";
```

Expected output:

```text
Asha borrowed Dune
Asha borrowed Emma
Asha has reached the limit of 2 loans
Dune is already lent to Asha
Asha returned Dune
Ben borrowed Dune
Asha borrowed Ulysses
```

The book stores which member has it (an object, not just a name), so `giveBack()` can update that member's loan
count. After returning Dune, Asha is under the limit again and can borrow Ulysses.
