## Learning objectives

By the end of this lesson you will be able to:

- declare class constants and static properties and methods, and access them with `self::` and `ClassName::`,
- write a named constructor (static factory method),
- implement `__toString`, and recognise `__get`, `__set` and `__isset`,
- compare objects with `==` and `===`,
- copy objects with `clone` and control deep copies with `__clone`,
- design small immutable **value objects**.

## Class constants

A **class constant** is a fixed value that belongs to the class, not to an object. Use them instead of "magic"
strings and numbers:

```php
class Order
{
    public const STATUS_NEW = 'new';
    private const TAX_RATE = 0.2;
}
echo Order::STATUS_NEW;
```

Constants are accessed with the **scope resolution operator** `::`: `Order::STATUS_NEW` from outside,
`self::TAX_RATE` from inside the class. They can have visibility like any other member. (Module 11 shows enums,
which are often an even better choice for a fixed set of statuses.)

## Static properties and methods

A `static` member also belongs to the class itself. There is exactly one copy, shared by all objects:

| | Instance member | Static member |
|---|---|---|
| Declared as | `public int $count` | `public static int $count` |
| Accessed with | `$obj->count`, `$this->count` | `ClassName::$count`, `self::$count` |
| One copy per | object | class |
| Has `$this` | yes | no (a static method has no current object) |

Good uses: counters across all instances, caches, and **named constructors** such as `Order::fromCents(2550)` that
create objects from different input formats with a readable name. Avoid using static properties as hidden global
variables: they make code hard to test because state survives between uses.

## Magic methods

Methods whose names start with two underscores are called by PHP automatically in certain situations. You already
know `__construct`. Others you will meet often:

| Method | Called when |
|---|---|
| `__toString(): string` | the object is used as a string (`echo $obj`, string interpolation, concatenation) |
| `__get(string $name)` | reading an inaccessible or missing property |
| `__set(string $name, mixed $value)` | writing an inaccessible or missing property |
| `__isset(string $name)` | `isset()` or `empty()` on such a property |
| `__clone()` | after `clone $obj` has made a shallow copy |

`__toString` is useful and safe. `__get`/`__set` are powerful but hide what properties exist from your editor and
from static analysis; use them sparingly (for example for a flexible settings bag).

## Comparing objects

- `$a == $b` is true when both objects are of the same class and all their properties are equal (`==`).
- `$a === $b` is true only when both variables refer to the **same instance**.

For domain objects, write an explicit `equals()` method: it states exactly what "equal" means.

## Cloning

`clone $obj` creates a new object and copies every property. The copy is **shallow**: if a property holds another
object, both the original and the clone share that inner object. Implement `__clone()` to clone inner objects too
(a deep copy) when the clone must be independent.

## Value objects

A **value object** represents a value such as an amount of money, a date range or an e-mail address. It has no
identity of its own: two `Money(1999, 'USD')` objects are interchangeable. Good value objects are:

- **immutable**: readonly properties; "changing" methods return a new object (`add()` returns a new `Money`),
- **self-validating**: the constructor rejects impossible values,
- **compared by value** with an `equals()` method,
- often `final`, so nobody can change their behaviour by subclassing.

Storing money as integer cents avoids floating-point rounding problems such as `0.1 + 0.2` not being exactly `0.3`.

#### Example: Constants, static counters and a named constructor

```php
<?php
declare(strict_types=1);

class Order
{
    public const STATUS_NEW = 'new';
    public const STATUS_PAID = 'paid';
    private const TAX_RATE = 0.2;

    private static int $nextId = 1;
    private static int $created = 0;

    public readonly int $id;
    public string $status = self::STATUS_NEW;

    public function __construct(public readonly float $net)
    {
        $this->id = self::$nextId++;
        self::$created++;
    }

    public function gross(): float
    {
        return round($this->net * (1 + self::TAX_RATE), 2);
    }

    public static function created(): int
    {
        return self::$created;
    }

    public static function fromCents(int $cents): self
    {
        return new self($cents / 100);
    }
}

$a = new Order(10.0);
$b = Order::fromCents(2550);
$b->status = Order::STATUS_PAID;

printf("Order %d: net %.2f gross %.2f (%s)\n", $a->id, $a->net, $a->gross(), $a->status);
printf("Order %d: net %.2f gross %.2f (%s)\n", $b->id, $b->net, $b->gross(), $b->status);
echo 'Orders created: ', Order::created(), "\n";
```

Expected output:

```text
Order 1: net 10.00 gross 12.00 (new)
Order 2: net 25.50 gross 30.60 (paid)
Orders created: 2
```

- `STATUS_NEW`/`STATUS_PAID` are public constants; `TAX_RATE` is private, usable only inside the class.
- `$nextId` and `$created` are static: one shared copy for all orders. Each constructor call takes the next id
  (`self::$nextId++` returns the old value, then increments) and counts the order.
- The readonly `$id` is assigned once, in the constructor.
- `fromCents()` is a named constructor: a static method that calls `new self(...)` with converted data.
- `Order::created()` is called on the class, not on an object.

#### Example: An immutable Money value object

```php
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
```

Expected output:

```text
Total: 24.49 USD
Price unchanged: 19.99 USD
bool(true)
bool(false)
bool(true)
Currency mismatch
```

- Both properties are readonly, so a `Money` object can never change after construction.
- `add()` returns a **new** object; `$price` still holds 19.99 afterwards.
- `__toString()` is called automatically by string interpolation (`"Total: $total"`) and by `.` concatenation.
  `intdiv` gives the whole units, `% 100` the cents, `%02d` pads them to two digits.
- `==` compares property values (true), `===` compares identity (false: two different instances), and `equals()`
  states the rule explicitly.
- Adding euros to dollars is rejected by the value object itself.

#### Example: Magic property access and deep cloning

```php
<?php
declare(strict_types=1);

class Settings
{
    private array $values = [];

    public function __get(string $name): mixed
    {
        return $this->values[$name] ?? null;
    }

    public function __set(string $name, mixed $value): void
    {
        echo "setting $name\n";
        $this->values[$name] = $value;
    }

    public function __isset(string $name): bool
    {
        return isset($this->values[$name]);
    }
}

class Address
{
    public function __construct(public string $city)
    {
    }
}

class Customer
{
    public function __construct(public string $name, public Address $address)
    {
    }

    public function __clone(): void
    {
        $this->address = clone $this->address;
    }
}

$s = new Settings();
$s->theme = 'dark';
echo 'theme = ', $s->theme, "\n";
var_dump(isset($s->language));

$original = new Customer('Ravi', new Address('Pune'));
$copy = clone $original;
$copy->name = 'Ravi (copy)';
$copy->address->city = 'Mumbai';
echo $original->name, ' lives in ', $original->address->city, "\n";
echo $copy->name, ' lives in ', $copy->address->city, "\n";
```

Expected output:

```text
setting theme
theme = dark
bool(false)
Ravi lives in Pune
Ravi (copy) lives in Mumbai
```

- `Settings` has no `theme` property, so `$s->theme = 'dark'` calls `__set('theme', 'dark')`, which prints a line and
  stores the value in the private array. Reading `$s->theme` calls `__get`.
- `isset($s->language)` calls `__isset`, which returns false because the key was never set.
- `clone $original` copies `name` and the handle of the `Address`. Without `__clone` both customers would share one
  address and moving the copy to Mumbai would move the original too.
- `__clone()` runs on the new copy and replaces its address with a clone, so the two customers are independent.

## Common mistakes

- **Using `$this` in a static method.** There is no object; use `self::` for static members or make the method an
  instance method.
- **Writing `self::$TAX_RATE` for a constant.** Constants have no `$`: `self::TAX_RATE`. Static properties do:
  `self::$count`.
- **Expecting `clone` to copy nested objects.** It is shallow unless you implement `__clone`.
- **Comparing value objects with `===`.** That checks identity; use `equals()` (or `==` if all properties are plain
  values).
- **Overusing `__get`/`__set`**, which hides typos: `$settings->thme` silently returns `null`.

## Key points

- Constants and static members belong to the class and are reached with `::`.
- Named constructors make object creation readable.
- `__toString` lets an object print itself; `__clone` controls copying.
- Value objects are immutable, self-validating and compared by value.
