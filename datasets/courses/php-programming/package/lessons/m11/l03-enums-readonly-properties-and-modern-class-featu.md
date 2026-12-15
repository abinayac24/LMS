## Learning objectives

By the end of this lesson you will be able to:

- declare pure and backed enums and use `cases()`, `from()` and `tryFrom()`,
- add methods, constants and interfaces to enums and use them with `match`,
- declare `readonly` properties and classes to build immutable value objects,
- use constructor promotion, `new` in initialisers and first-class callable syntax.

## Why enums

Strings such as `'pending'` and `'shipped'` scattered through code invite typos and invalid values. An **enum** defines a closed set of named values as a type: `enum Status { case Pending; case Shipped; }`. A function that takes a `Status` can only receive one of the cases; the type checker and your editor know the full list. Enum cases are objects (singletons), so `Status::Pending === Status::Pending` is true and `match` can switch over them safely.

A **backed enum** gives every case a scalar value (`enum Status: string { case Pending = 'pending'; }`), which is how you store it in a database or JSON. `Status::from('pending')` returns the case or throws `ValueError`; `Status::tryFrom('x')` returns `null` for an unknown value, which suits untrusted input. `Status::cases()` returns all cases. Enums may contain methods, static methods, constants and implement interfaces, but they cannot have instance properties, and cannot be extended.

## match with enums

`match` is an expression that returns a value, compares strictly and throws `UnhandledMatchError` when no arm matches. Without a `default` arm it acts as an exhaustiveness check: add a case to the enum and every `match` missing it fails loudly instead of silently doing nothing.

## Readonly and immutability

A `readonly` property can be set once, from inside the class, and never changed. Combined with constructor promotion it produces compact **value objects**: `final class Money { public function __construct(public readonly int $cents, public readonly string $currency) {} }`. PHP 8.2 added `readonly class`, which makes every property readonly. Instead of modifying such an object you create a modified copy (`withCents()`), which makes the code easier to reason about because nobody can change a value behind your back.

## Other modern features

- **Constructor promotion** declares and assigns properties in the constructor signature.
- **Named arguments** (`new Money(cents: 500, currency: 'EUR')`) make calls self-documenting.
- **`new` in initialisers** (8.1) allows default object arguments.
- **First-class callable syntax** (`strlen(...)`, `$obj->method(...)`) creates a `Closure` from any callable.
- **`never` return type**, **`static` return type** and **nullsafe operator** `?->` shorten defensive code.

#### Example: Backed enum with methods and match

```php
<?php
declare(strict_types=1);

enum Status: string
{
    case Pending = 'pending';
    case Shipped = 'shipped';
    case Delivered = 'delivered';
    case Cancelled = 'cancelled';

    public function label(): string
    {
        return match ($this) {
            self::Pending => 'Waiting for dispatch',
            self::Shipped => 'On the way',
            self::Delivered => 'Delivered',
            self::Cancelled => 'Cancelled',
        };
    }

    public function isFinal(): bool
    {
        return in_array($this, [self::Delivered, self::Cancelled], true);
    }

    /** @return list<self> */
    public function next(): array
    {
        return match ($this) {
            self::Pending => [self::Shipped, self::Cancelled],
            self::Shipped => [self::Delivered],
            default => [],
        };
    }
}

foreach (Status::cases() as $s) {
    printf("%-10s %-22s final=%s next=%s\n", $s->value, $s->label(), $s->isFinal() ? 'yes' : 'no',
        implode(',', array_map(fn (Status $n) => $n->name, $s->next())) ?: '-');
}
var_dump(Status::tryFrom('shipped'), Status::tryFrom('lost'));
try {
    Status::from('lost');
} catch (ValueError $e) {
    echo $e->getMessage(), "\n";
}
```

Expected output:

```text
pending    Waiting for dispatch   final=no next=Shipped,Cancelled
shipped    On the way             final=no next=Delivered
delivered  Delivered              final=yes next=-
cancelled  Cancelled              final=yes next=-
enum(Status::Shipped)
NULL
"lost" is not a valid backing value for enum Status
```

Each case carries its stored value (`->value`) and its identifier (`->name`). `match` returns the label, and `tryFrom` is the safe way to convert untrusted input; `from` throws `ValueError`.

#### Example: Readonly value object with withers

```php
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
```

Expected output:

```text
INR 25.00
Cannot modify readonly property Money::$cents
Currency mismatch
```

The properties are set once in the promoted constructor. Writing to a `readonly` property raises an `Error`; `add` returns a new object instead of changing the old one. Money is stored in integer cents to avoid floating-point rounding.

#### Example: Enum implementing an interface and first-class callables

```php
<?php
declare(strict_types=1);

interface HasLabel
{
    public function label(): string;
}

enum Priority: int implements HasLabel
{
    case Low = 1;
    case Normal = 5;
    case High = 10;

    public const DEFAULT = self::Normal;

    public function label(): string { return ucfirst(strtolower($this->name)) . " ({$this->value})"; }

    public static function fromScore(int $score): self
    {
        return match (true) {
            $score >= 8 => self::High,
            $score >= 4 => self::Normal,
            default => self::Low,
        };
    }
}

$labels = array_map(fn (Priority $p) => $p->label(), Priority::cases());
echo implode(', ', $labels), "\n";
echo Priority::fromScore(9)->label(), ' / ', Priority::DEFAULT->label(), "\n";

$upper = strtoupper(...);                  // first-class callable syntax
echo implode(' ', array_map($upper, ['low', 'normal'])), "\n";
$label = Priority::High->label(...);
echo $label(), "\n";
```

Expected output:

```text
Low (1), Normal (5), High (10)
High (10) / Normal (5)
LOW NORMAL
High (10)
```

An enum can implement an interface, define constants and static factories. `match (true)` evaluates conditions in order. `strtoupper(...)` and `Priority::High->label(...)` turn functions and methods into `Closure` objects.

## Common mistakes

- Comparing enum cases with `==` against their string values (compare with the case, or use `->value`).
- Calling `from()` on untrusted input without handling `ValueError` (use `tryFrom`).
- Adding a `default` arm to a `match` over an enum, which defeats the exhaustiveness check.
- Trying to modify a `readonly` property after construction, or cloning and changing it (use a new object).
- Using `float` for money; store integer minor units.
