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

#### Example: A Product class with properties and methods

```php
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
```

Expected output:

```text
Pen: 1.50 (40, in stock)
Desk lamp: 24.99 (0, sold out)
Stock value of pens: 60.00
bool(true)
```

- `class Product { ... }` declares three typed properties with defaults and three methods.
- `isInStock()` reads `$this->stock`, the stock of whichever object the method is called on.
- `describe()` reuses `isInStock()` through `$this` and formats the result with `sprintf` (`%.2f` = two decimals).
- `new Product()` is called twice: `$pen` and `$lamp` are two independent objects. `$lamp->stock` keeps its default
  `0`, so it is reported as sold out.
- `instanceof` confirms that `$pen` was created from `Product`.

#### Example: Two variables, one object

```php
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
```

Expected output:

```text
first: 1, second: 1
after addThree: 4
other: 0
bool(true)
bool(false)
```

- `increment()` returns `$this`, so calls can be chained: `$c->increment()->increment()`.
- `$second = $first;` does not copy the counter; both variables now refer to the same object, so incrementing through
  `$second` is visible through `$first`.
- `addThree()` receives a copy of the handle. It changes the object the caller passed in, without `&` and without
  returning anything: the count goes from 1 to 4.
- `$other` is a new object with its own `count`.
- `===` is true for the two handles of the same object and false for two different objects.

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
