## Learning objectives

By the end of this lesson you will be able to:

- write a constructor that puts every new object into a valid state,
- use constructor property promotion to remove boilerplate,
- choose between `public`, `protected` and `private` visibility,
- protect data with `readonly` properties,
- explain encapsulation and why it makes code safer to change.

## The constructor

In the previous lesson every object started with default values and the caller filled in the properties one by one.
Nothing stopped a caller from forgetting the name or setting a negative price. A **constructor** is a special method
named `__construct` that PHP calls automatically inside `new`. Its arguments become the arguments of `new`:

```php
class Product
{
    public string $name;
    public float $price;

    public function __construct(string $name, float $price)
    {
        if ($price < 0) {
            throw new InvalidArgumentException('Price cannot be negative');
        }
        $this->name = $name;
        $this->price = $price;
    }
}

$p = new Product('Pen', 1.5);
```

The constructor is the one place where you guarantee that an object is complete and valid. If the data is wrong,
throw an exception (module 12 covers exceptions in depth): the object is then never created.

## Constructor property promotion

Declaring a property, repeating it as a parameter and assigning it is repetitive. PHP 8 lets you declare the
property **in the parameter list** by adding a visibility keyword:

```php
class Product
{
    public function __construct(
        public string $name,
        public float $price = 0.0,
    ) {
    }
}
```

This is exactly equivalent to the longer version without the validation. Promoted and ordinary properties can be
mixed, and the constructor body can still contain validation code; it runs after the promoted properties have been
assigned. A trailing comma after the last parameter is allowed and keeps diffs clean.

## Visibility

Every property, method and constant has a **visibility** that controls who may use it:

| Keyword | Accessible from | Typical use |
|---|---|---|
| `public` | anywhere | the operations the class offers to the outside world |
| `protected` | the class itself and its subclasses | extension points for inheritance (module 11) |
| `private` | only the class that declares it | internal state and helper methods |

Accessing a private member from outside throws an `Error` such as
`Cannot access private property BankAccount::$balance`.

### Encapsulation

**Encapsulation** means hiding the internal data and exposing a small set of methods that keep it consistent. A bank
account should never have its balance set directly; it changes only through `deposit()` and `withdraw()`, which
enforce the rules. Benefits:

- **Invariants hold**: no code path can produce a negative deposit or an overdrawn account.
- **Freedom to change**: you can store the balance in cents instead of a float later without breaking any caller,
  because callers only use the methods.
- **Easier debugging**: if the balance is wrong, only a few methods can be responsible.

A good default is: properties `private`, methods `public` only if outsiders need them.

## Readonly properties

A property declared `readonly` (PHP 8.1) can be assigned **once**, from inside the class (normally in the
constructor). Any later write, from inside or outside, throws an `Error`:
`Cannot modify readonly property BankAccount::$owner`. Readonly properties may be `public`, because reading them is
harmless and writing is impossible, which removes the need for many getter methods. Rules to remember:

- a readonly property must have a type,
- it cannot have a default value (the constructor sets it),
- since PHP 8.2 a whole class can be declared `readonly class Point { ... }`, making every property readonly.

## Uninitialized typed properties

A typed property without a default and not set by the constructor is **uninitialized**. It is not `null`; reading
it throws `Error: Typed property X::$y must not be accessed before initialization`. Constructors avoid this
because they set everything up front.

#### Example: An encapsulated bank account

```php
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
```

Expected output:

```text
Asha has 350.50 EUR
bool(false)
bool(true)
Now: 300.00 EUR
Error: Deposit must be positive
Error: Cannot modify readonly property BankAccount::$owner
Error: Cannot access private property BankAccount::$balance
```

- `private float $balance` is internal state; only the class's own methods change it.
- The constructor promotes two parameters: `owner` (public but readonly) and `currency` (private, default `'EUR'`).
  Its body is empty because promotion already assigns both.
- `deposit(100)` passes an `int`; widening `int` to `float` is allowed even in strict mode.
- `withdraw(500)` returns `false` because the balance is only 350.50; the balance stays unchanged.
- The three `try` blocks show the three protections: a business rule (negative deposit), a readonly property
  (owner cannot be changed) and visibility (the private balance cannot even be read from outside).

#### Example: Constructors guarantee a valid object

```php
<?php
declare(strict_types=1);

class Draft
{
    public string $title;
}

class Article
{
    public function __construct(
        public readonly string $title,
        public readonly array $tags = [],
    ) {
        if (trim($title) === '') {
            throw new InvalidArgumentException('Title is required');
        }
    }
}

$d = new Draft();
try {
    echo $d->title;
} catch (Error $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}

$a = new Article('Learning PHP', ['php', 'oop']);
echo $a->title, ' [', implode(', ', $a->tags), "]\n";

try {
    new Article('   ');
} catch (InvalidArgumentException $e) {
    echo 'Rejected: ', $e->getMessage(), "\n";
}
```

Expected output:

```text
Error: Typed property Draft::$title must not be accessed before initialization
Learning PHP [php, oop]
Rejected: Title is required
```

- `Draft` has a typed property with no default and no constructor, so a new `Draft` has an uninitialized title;
  reading it throws an `Error` (`get_class($e)` prints the class name of the exception object).
- `Article` promotes both parameters as readonly and validates the title in the constructor body, which runs after
  promotion.
- A blank title makes the constructor throw, so the invalid article object never exists.

## Common mistakes

- **Validating in a setter but not in the constructor**, so invalid data can still enter through `new`.
- **Making every property public** "to keep it simple". Any code can then break the object's rules.
- **Forgetting the visibility keyword** on a promoted parameter: `function __construct(string $name)` does not
  create a property; only `public/protected/private string $name` does.
- **Trying to give a readonly property a default value** or assigning it twice; both are errors.
- **Using `private` when subclasses need access.** Use `protected` for members meant to be extended (module 11).

## Key points

- `__construct` runs inside `new`; use it to make every object valid from the start.
- Constructor promotion declares and assigns properties in one step.
- Prefer `private` state with `public` methods: that is encapsulation.
- `readonly` properties are set once and then frozen.
