"""Module 10: Classes and Objects."""

from h import A, C, L, MOD, Q, links

# ---------------------------------------------------------------------------------------------------------------
L1 = L("Classes, Objects, Properties and Methods", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between a class and an object,
- declare a class with typed properties and methods,
- create objects with `new` and use them with the `->` operator,
- use `$this` inside a method to reach the current object,
- explain why two variables can point at the same object.

## Why objects

Up to now your programs kept data in variables and arrays and processed it with functions. That works, but as
programs grow you end up passing the same array to ten functions, and nothing stops a typo such as
`$product['prcie']` from silently creating a new key. **Object-oriented programming (OOP)** groups data and the
code that works on that data into one unit with a fixed shape.

- A **class** is a blueprint: it describes which data (properties) and which behaviour (methods) something has.
- An **object** (also called an *instance*) is one concrete thing built from that blueprint, with its own values.

One `Product` class can produce thousands of product objects, each with its own name and price, all sharing the
same methods.

## Declaring a class

```php
class Product
{
    public string $name = '';
    public float $price = 0.0;

    public function label(): string
    {
        return $this->name . ' costs ' . $this->price;
    }
}
```

| Part | Meaning |
|---|---|
| `class Product` | declares a class; by convention class names use `PascalCase` |
| `public string $name = '';` | a **property** with visibility `public`, type `string` and a default value |
| `public function label(): string` | a **method**: a function that belongs to the class |
| `$this` | inside a method, the object the method was called on |
| `->` | the object operator: reach a property or call a method of an object |

Notice that properties are written with `$` in the declaration (`public string $name`) but **without** `$` after
the arrow (`$this->name`). Writing `$this->$name` means something different (a property whose name is stored in
the variable `$name`) and is a classic beginner bug.

## Creating and using objects

`new Product()` allocates a fresh object, gives every property its default value and returns the object. You then
read and write properties and call methods through the variable:

```php
$p = new Product();
$p->name = 'Pen';
echo $p->label();
```

Each object has its own copy of every (non-static) property. Changing `$p->name` does not affect any other
`Product`.

### Typed properties

Since PHP 7.4 properties can (and in modern code should) declare a type. With `declare(strict_types=1);` at the top
of the file, assigning a value of the wrong type throws a `TypeError` instead of quietly converting it. One
exception is the safe widening of `int` to `float`, which is always allowed. A typed property without a default
value starts **uninitialized**: reading it before assigning throws an `Error`. You will meet that in the next lesson.

## Methods and `$this`

A method is a function declared inside the class. It can use the object's own data through `$this`, and it can call
other methods of the same object, e.g. `$this->isInStock()`. Methods keep logic next to the data it needs; callers do
not have to know how "in stock" is computed, they just ask.

Method names use `camelCase`. A method that returns nothing declares `: void`; a method that returns the object
itself can declare `: static` (or `: self`), which enables **method chaining**: `$counter->increment()->increment()`.

## Objects are handled by reference-like handles

A variable does not contain the object itself, it contains a **handle** that identifies the object. Assigning the
variable to another variable, or passing it to a function, copies the handle, not the object. Both variables then
point at the **same** object, so a change made through one is visible through the other. This is very different from
arrays, which are copied on assignment. To get a real second object you must create one with `new` or copy one with
`clone` (lesson 3).

The `===` operator on two objects is true only when both sides are the same instance; `instanceof` checks whether an
object was built from a class (or a subclass of it).
""", code=[
    C("A Product class with properties and methods", r"""
<?php
declare(strict_types=1);

class Product
{
    public string $name = '';
    public float $price = 0.0;
    public int $stock = 0;

    public function isInStock(): bool
    {
        return $this->stock > 0;
    }

    public function totalValue(): float
    {
        return $this->price * $this->stock;
    }

    public function describe(): string
    {
        $status = $this->isInStock() ? 'in stock' : 'sold out';
        return sprintf('%s: %.2f (%d, %s)', $this->name, $this->price, $this->stock, $status);
    }
}

$pen = new Product();
$pen->name = 'Pen';
$pen->price = 1.5;
$pen->stock = 40;

$lamp = new Product();
$lamp->name = 'Desk lamp';
$lamp->price = 24.99;

echo $pen->describe(), "\n";
echo $lamp->describe(), "\n";
printf("Stock value of pens: %.2f\n", $pen->totalValue());
var_dump($pen instanceof Product);
""", r"""
Pen: 1.50 (40, in stock)
Desk lamp: 24.99 (0, sold out)
Stock value of pens: 60.00
bool(true)
""", r"""
- `class Product { ... }` declares three typed properties with defaults and three methods.
- `isInStock()` reads `$this->stock`, the stock of whichever object the method is called on.
- `describe()` reuses `isInStock()` through `$this` and formats the result with `sprintf` (`%.2f` = two decimals).
- `new Product()` is called twice: `$pen` and `$lamp` are two independent objects. `$lamp->stock` keeps its default
  `0`, so it is reported as sold out.
- `instanceof` confirms that `$pen` was created from `Product`.
"""),
    C("Two variables, one object", r"""
<?php
declare(strict_types=1);

class Counter
{
    public int $count = 0;

    public function increment(): static
    {
        $this->count++;
        return $this;
    }
}

function addThree(Counter $c): void
{
    $c->increment()->increment()->increment();
}

$first = new Counter();
$second = $first;          // copies the handle: same object
$second->increment();
echo "first: {$first->count}, second: {$second->count}\n";

addThree($first);
echo "after addThree: {$first->count}\n";

$other = new Counter();
echo "other: {$other->count}\n";
var_dump($first === $second, $first === $other);
""", r"""
first: 1, second: 1
after addThree: 4
other: 0
bool(true)
bool(false)
""", r"""
- `increment()` returns `$this`, so calls can be chained: `$c->increment()->increment()`.
- `$second = $first;` does not copy the counter; both variables now refer to the same object, so incrementing through
  `$second` is visible through `$first`.
- `addThree()` receives a copy of the handle. It changes the object the caller passed in, without `&` and without
  returning anything: the count goes from 1 to 4.
- `$other` is a new object with its own `count`.
- `===` is true for the two handles of the same object and false for two different objects.
""")
], after=r"""
## Common mistakes

- **Writing `$this->$name` instead of `$this->name`.** The extra `$` turns it into a dynamic property lookup.
- **Forgetting `$this->` inside a method.** `$stock` inside a method is a local variable, not the property; with
  error reporting on you get an "Undefined variable" warning.
- **Expecting `$b = $a;` to copy an object.** It copies the handle. Use `clone` when you really need a copy.
- **Creating properties on the fly** (`$pen->colour = 'blue'` for an undeclared property). Since PHP 8.2 this
  "dynamic property" is deprecated; declare every property in the class.
- **Putting all logic outside the class** and using the object as a plain data bag. If a function needs only the
  object's data, it usually belongs in the class as a method.

## Key points

- A class is a blueprint; `new` creates objects (instances) from it.
- Properties hold data, methods hold behaviour; `$this` is the current object.
- Declare property types and use `strict_types` to catch mistakes early.
- Object variables hold handles: assignment and argument passing share the same object.
""", links=links("oop_basic", "oop", "traversy_oop"))

# ---------------------------------------------------------------------------------------------------------------
L2 = L("Constructors, Visibility and Readonly Properties", 50, r"""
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
""", code=[
    C("An encapsulated bank account", r"""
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
""", r"""
Asha has 350.50 EUR
bool(false)
bool(true)
Now: 300.00 EUR
Error: Deposit must be positive
Error: Cannot modify readonly property BankAccount::$owner
Error: Cannot access private property BankAccount::$balance
""", r"""
- `private float $balance` is internal state; only the class's own methods change it.
- The constructor promotes two parameters: `owner` (public but readonly) and `currency` (private, default `'EUR'`).
  Its body is empty because promotion already assigns both.
- `deposit(100)` passes an `int`; widening `int` to `float` is allowed even in strict mode.
- `withdraw(500)` returns `false` because the balance is only 350.50; the balance stays unchanged.
- The three `try` blocks show the three protections: a business rule (negative deposit), a readonly property
  (owner cannot be changed) and visibility (the private balance cannot even be read from outside).
"""),
    C("Constructors guarantee a valid object", r"""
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
""", r"""
Error: Typed property Draft::$title must not be accessed before initialization
Learning PHP [php, oop]
Rejected: Title is required
""", r"""
- `Draft` has a typed property with no default and no constructor, so a new `Draft` has an uninitialized title;
  reading it throws an `Error` (`get_class($e)` prints the class name of the exception object).
- `Article` promotes both parameters as readonly and validates the title in the constructor body, which runs after
  promotion.
- A blank title makes the constructor throw, so the invalid article object never exists.
""")
], after=r"""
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
""", links=links("constructors", "visibility"))

# ---------------------------------------------------------------------------------------------------------------
L3 = L("Static Members, Class Constants and Magic Methods", 50, r"""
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
""", code=[
    C("Constants, static counters and a named constructor", r"""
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
""", r"""
Order 1: net 10.00 gross 12.00 (new)
Order 2: net 25.50 gross 30.60 (paid)
Orders created: 2
""", r"""
- `STATUS_NEW`/`STATUS_PAID` are public constants; `TAX_RATE` is private, usable only inside the class.
- `$nextId` and `$created` are static: one shared copy for all orders. Each constructor call takes the next id
  (`self::$nextId++` returns the old value, then increments) and counts the order.
- The readonly `$id` is assigned once, in the constructor.
- `fromCents()` is a named constructor: a static method that calls `new self(...)` with converted data.
- `Order::created()` is called on the class, not on an object.
"""),
    C("An immutable Money value object", r"""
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
""", r"""
Total: 24.49 USD
Price unchanged: 19.99 USD
bool(true)
bool(false)
bool(true)
Currency mismatch
""", r"""
- Both properties are readonly, so a `Money` object can never change after construction.
- `add()` returns a **new** object; `$price` still holds 19.99 afterwards.
- `__toString()` is called automatically by string interpolation (`"Total: $total"`) and by `.` concatenation.
  `intdiv` gives the whole units, `% 100` the cents, `%02d` pads them to two digits.
- `==` compares property values (true), `===` compares identity (false: two different instances), and `equals()`
  states the rule explicitly.
- Adding euros to dollars is rejected by the value object itself.
"""),
    C("Magic property access and deep cloning", r"""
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
""", r"""
setting theme
theme = dark
bool(false)
Ravi lives in Pune
Ravi (copy) lives in Mumbai
""", r"""
- `Settings` has no `theme` property, so `$s->theme = 'dark'` calls `__set('theme', 'dark')`, which prints a line and
  stores the value in the private array. Reading `$s->theme` calls `__get`.
- `isset($s->language)` calls `__isset`, which returns false because the key was never set.
- `clone $original` copies `name` and the handle of the `Address`. Without `__clone` both customers would share one
  address and moving the copy to Mumbai would move the original too.
- `__clone()` runs on the new copy and replaces its address with a clone, so the two customers are independent.
""")
], after=r"""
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
""", links=links("static", "magic", "constants"))

# ---------------------------------------------------------------------------------------------------------------
PRACTICE = L("Practice: Classes and Objects", 60, r"""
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
""", code=[
    C("Solution 1: Rectangle", r"""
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
""", r"""
4x2.5: area 10.00, perimeter 13.00, square: no
3x3: area 9.00, perimeter 12.00, square: yes
Rejected: Sides must be greater than zero
""", r"""
`%g` prints a float without trailing zeros (4 and 2.5). The integer arguments `4` and `3` are widened to `float`, so
`isSquare()` compares `3.0 === 3.0`.
"""),
    C("Solution 2: Shopping cart", r"""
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
""", r"""
Notebook    2 x   3.49 =    6.98
Pen         3 x   1.20 =    3.60
Units: 5
Total: 10.58
""", r"""
Items are keyed by name, so adding `Pen` a second time increases the existing quantity (1 + 2 = 3). Removing the
stapler deletes its key. Prices are kept in integer cents and only formatted for display.
"""),
    C("Solution 3: Temperature value object", r"""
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
""", r"""
98.6 F = 37.0 C
100 C = 212.0 F
Fever check: 38.5 C (original still 37.0 C)
bool(true)
Below absolute zero: -300 C
""", r"""
The constructor is `private`, so the only ways to create a temperature are the two named constructors. 98.6 F
converts to 36.99999... C, which `equals()` treats as 37 because it compares with a tolerance instead of `===`.
`-300` was passed as an int and widened to float; interpolating the float `-300.0` prints `-300`.
"""),
    C("Solution 4: The fixed visit counter", r"""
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
""", r"""
Visits: 3
""", r"""
Both fixes are about `$this->`: properties are always reached through the object, and the property name after `->`
has no `$`.
"""),
    C("Solution 5: Library loans", r"""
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
""", r"""
Asha borrowed Dune
Asha borrowed Emma
Asha has reached the limit of 2 loans
Dune is already lent to Asha
Asha returned Dune
Ben borrowed Dune
Asha borrowed Ulysses
""", r"""
The book stores which member has it (an object, not just a name), so `giveBack()` can update that member's loan
count. After returning Dune, Asha is under the limit again and can borrow Ulysses.
""")
])

# ---------------------------------------------------------------------------------------------------------------
QUIZ = L("Quiz: Classes and Objects", 25, r"""
## Learning objectives

- Check your understanding of classes, objects, constructors, visibility, static members and value objects.

Answer every question first, then compare with the answer key at the end.
""", quiz=[
    Q("mcq", "Which statement creates an object from the class `Invoice`?", 2,
      "`new` followed by the class name (and constructor arguments) creates an instance.",
      options=["Invoice::create;", "$i = Invoice();", "$i = new Invoice();", "$i = clone Invoice;"]),
    Q("output", "What does this program print?", "2",
      "`$b = $a` copies the object handle, so `$a` and `$b` are the same object and both increments apply to it.",
      code=r"""<?php
class Box { public int $n = 0; }
$a = new Box();
$b = $a;
$a->n++;
$b->n++;
echo $a->n;"""),
    Q("truefalse", "A `private` property of a class can be read by a subclass that extends it.", False,
      "`private` restricts access to the declaring class only; use `protected` for subclass access."),
    Q("multi", "Which statements about `readonly` properties are true?", [0, 2],
      "A readonly property must be typed and is initialised once from inside the class. It cannot have a default "
      "value, and a second write throws an `Error`.",
      options=["They must declare a type", "They can be given a default value in the declaration",
               "Writing them a second time throws an Error", "They can only be private"]),
    Q("fill", "Complete the code so the static counter is incremented inside the constructor: `____::$count++;`",
      "self", "Inside a class, `self::$count` reaches the class's own static property."),
    Q("debug", "This method should return the product name. What is wrong and how do you fix it?",
      "`$this->$name` uses the value of an undefined local variable `$name` as the property name. Write "
      "`return $this->name;` (no `$` after the arrow).",
      "After `->`, the property name is written without `$`; a `$` makes the name dynamic.",
      code=r"""public function getName(): string
{
    return $this->$name;
}"""),
    Q("mcq", "What is the difference between `$a == $b` and `$a === $b` for two objects?", 1,
      "`==` compares class and property values; `===` is true only for the same instance.",
      options=["There is none", "`==` compares property values, `===` checks that both are the same instance",
               "`===` compares property values, `==` checks identity", "Objects cannot be compared"]),
    Q("output", "What does this print?", "Pune",
      "`clone` is shallow, so right after cloning both customers share one `Address`. But the program does not "
      "change that shared object: it assigns a brand-new `Address` to the copy's property, so the original still "
      "points at Pune. Replacing a property is different from mutating a shared object (`$b->address->city = "
      "'Delhi'` would have changed both).",
      code=r"""<?php
class Address { public function __construct(public string $city) {} }
class Customer { public function __construct(public Address $address) {} }
$a = new Customer(new Address('Pune'));
$b = clone $a;
$b->address = new Address('Delhi');
echo $a->address->city;"""),
    Q("short", "What is a named constructor, and why would you write one?",
      "A public static method that creates and returns an instance (e.g. `Money::fromCents(1999)` or "
      "`Temperature::fromFahrenheit(98.6)`).",
      "It gives object creation a descriptive name and lets one class be built from different input formats, "
      "while the real constructor can stay private and validate in one place."),
    Q("truefalse", "Inside a static method you can use `$this`.", False,
      "A static method is called on the class, not on an object, so there is no `$this`."),
])

# ---------------------------------------------------------------------------------------------------------------
ASSIGN = L("Assignment: Grade Book Class", 90, r"""
## Learning objectives

- Design a small set of cooperating classes with encapsulated state.
- Validate input in constructors and methods.
- Produce a formatted report from objects.

Read the brief, write your solution as one script, and test it with the scenario in the requirements before you
look at the reference solution.
""", assignment=A(
    "Grade Book",
    r"""
A teacher wants a small grade book for one course. Students are identified by a roll number. Each student can
receive several marks (0 to 100). The teacher needs averages, letter grades, the top student and a printed report.
Model this with classes: a `Student` with private marks, and a `GradeBook` that owns the students.
""",
    [
        "`Student` has promoted readonly `roll` (string) and `name` (string), a private array of marks and methods "
        "`addMark(int $mark)`, `average(): float` (0.0 when no marks) and `letter(): string`.",
        "`addMark` rejects marks outside 0..100 with an `InvalidArgumentException` whose message names the mark.",
        "Letter grades use class constants for the thresholds: A for an average of at least 85, B for at least 70, "
        "C for at least 50, otherwise F.",
        "`GradeBook` keeps students in a private array keyed by roll number; `enrol()` refuses a duplicate roll "
        "number with an exception; `mark(string $roll, int $mark)` refuses an unknown roll number.",
        "`GradeBook::top(): ?Student` returns the student with the highest average (null when empty).",
        "`GradeBook::report(): string` returns one line per student, sorted by roll number, with average to one "
        "decimal and the letter, followed by a class average line.",
        "The script enrols three students, records marks, demonstrates every validation error (caught and printed) "
        "and prints the report and the top student.",
    ],
    [("Student class: encapsulation, average and letter grades with constants", 25),
     ("Validation of marks, duplicate and unknown roll numbers", 20),
     ("GradeBook: storage, top student, sorted report", 25),
     ("Correct, readable output for the scenario", 15),
     ("Code quality: types, strict_types, naming, no duplicated logic", 15)],
    ["Store marks as `int[]`; `array_sum($marks) / count($marks)` gives the average (guard against zero marks).",
     "`ksort()` sorts an array by key, which gives you the roll-number order for the report.",
     "Keep the letter thresholds in constants like `private const A = 85;` and check them from the highest down."],
    C("Grade book reference solution", r"""
<?php
declare(strict_types=1);

class Student
{
    private const A = 85;
    private const B = 70;
    private const C = 50;

    /** @var int[] */
    private array $marks = [];

    public function __construct(
        public readonly string $roll,
        public readonly string $name,
    ) {
    }

    public function addMark(int $mark): void
    {
        if ($mark < 0 || $mark > 100) {
            throw new InvalidArgumentException("Mark $mark is outside 0..100");
        }
        $this->marks[] = $mark;
    }

    public function average(): float
    {
        return $this->marks === [] ? 0.0 : array_sum($this->marks) / count($this->marks);
    }

    public function letter(): string
    {
        $avg = $this->average();
        return match (true) {
            $avg >= self::A => 'A',
            $avg >= self::B => 'B',
            $avg >= self::C => 'C',
            default => 'F',
        };
    }
}

class GradeBook
{
    /** @var array<string, Student> */
    private array $students = [];

    public function __construct(public readonly string $course)
    {
    }

    public function enrol(Student $s): void
    {
        if (isset($this->students[$s->roll])) {
            throw new InvalidArgumentException("Roll number {$s->roll} is already enrolled");
        }
        $this->students[$s->roll] = $s;
    }

    public function mark(string $roll, int $mark): void
    {
        if (!isset($this->students[$roll])) {
            throw new InvalidArgumentException("Unknown roll number $roll");
        }
        $this->students[$roll]->addMark($mark);
    }

    public function top(): ?Student
    {
        $best = null;
        foreach ($this->students as $s) {
            if ($best === null || $s->average() > $best->average()) {
                $best = $s;
            }
        }
        return $best;
    }

    public function report(): string
    {
        $sorted = $this->students;
        ksort($sorted);
        $lines = ["Report for {$this->course}"];
        $sum = 0.0;
        foreach ($sorted as $s) {
            $lines[] = sprintf('%-4s %-8s %5.1f  %s', $s->roll, $s->name, $s->average(), $s->letter());
            $sum += $s->average();
        }
        $classAvg = $sorted === [] ? 0.0 : $sum / count($sorted);
        $lines[] = sprintf('Class average: %.1f', $classAvg);
        return implode("\n", $lines) . "\n";
    }
}

$book = new GradeBook('PHP-101');
$book->enrol(new Student('R03', 'Chen'));
$book->enrol(new Student('R01', 'Amara'));
$book->enrol(new Student('R02', 'Bilal'));

foreach ([['R01', 92], ['R01', 81], ['R02', 64], ['R02', 70], ['R03', 45], ['R03', 58]] as [$roll, $mark]) {
    $book->mark($roll, $mark);
}

$attempts = [
    fn () => $book->mark('R02', 105),
    fn () => $book->mark('R09', 50),
    fn () => $book->enrol(new Student('R01', 'Someone')),
];
foreach ($attempts as $attempt) {
    try {
        $attempt();
    } catch (InvalidArgumentException $e) {
        echo 'Error: ', $e->getMessage(), "\n";
    }
}

echo $book->report();
$top = $book->top();
echo 'Top student: ', $top?->name ?? 'none', "\n";
""", r"""
Error: Mark 105 is outside 0..100
Error: Unknown roll number R09
Error: Roll number R01 is already enrolled
Report for PHP-101
R01  Amara     86.5  A
R02  Bilal     67.0  C
R03  Chen      51.5  C
Class average: 68.3
Top student: Amara
""", r"""
- Marks are private to `Student`; the only way in is `addMark()`, which validates the range.
- `letter()` uses `match (true)` to test the constant thresholds from highest to lowest.
- `GradeBook` keys students by roll number, which makes duplicate detection and lookup a single `isset()`.
- `report()` sorts a copy of the array with `ksort` (arrays are copied on assignment, objects inside are shared).
- The error scenarios are wrapped in arrow functions so one loop can try each and print the message.
- Class average: (86.5 + 67 + 51.5) / 3 = 68.33, printed as 68.3. `$top?->name` uses the null-safe operator.
""")))

MODULE = MOD(
    "Classes and Objects",
    "Object-oriented PHP from the ground up: classes and objects, properties and methods, constructors and "
    "promotion, visibility and encapsulation, readonly properties, static members and constants, magic methods, "
    "cloning and value objects.",
    [L1, L2, L3], PRACTICE, QUIZ, ASSIGN,
    concepts_title="Classes and objects",
    concepts_desc="Build your own types: properties, methods, constructors, visibility, static members and value objects.",
)
