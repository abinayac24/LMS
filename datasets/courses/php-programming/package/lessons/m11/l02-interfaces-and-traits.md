## Learning objectives

By the end of this lesson you will be able to:

- define a contract with an interface and implement several interfaces in one class,
- program against interfaces to make code replaceable and testable,
- reuse behaviour with traits, including conflict resolution and abstract trait methods,
- choose between abstract classes, interfaces and traits.

## Interfaces

An **interface** lists methods (and constants) that a class promises to provide, without any code. A class declares `implements Interface` and must supply every method with a compatible signature. A class may implement many interfaces, which gives PHP the flexibility that single inheritance lacks. The key benefit is that other code can depend on the interface instead of a concrete class: a `Mailer` interface can be implemented by an SMTP sender in production and by a fake recorder in tests, and the code that sends mail does not change. This is the idea behind **dependency inversion**: depend on abstractions.

Interfaces can extend other interfaces, and PHP ships useful ones that unlock language features: `Countable` (`count($obj)`), `ArrayAccess` (`$obj['key']`), `IteratorAggregate` (`foreach` over an object), `Stringable` (`__toString`) and `JsonSerializable`. Method names, parameters and return types are part of the contract, so give them real types.

## Traits

A **trait** is a bundle of methods and properties that can be *copied into* classes with `use TraitName;`. It solves code reuse across unrelated classes without inheritance: logging, timestamps, a simple event list. A trait is not a type: you cannot create an instance of it or write `instanceof SomeTrait`.

When two traits supply the same method name, PHP reports a conflict; resolve it with `insteadof` (choose one) and `as` (rename or change visibility). A trait may declare an `abstract` method that the using class must provide, and may contain `static` members. Properties defined by a trait become part of the class, so avoid properties that clash with the class's own.

## Choosing the tool

| Need | Use |
|---|---|
| A contract that unrelated classes can fulfil, for callers to depend on | interface |
| Shared code plus a required hook in a family of related classes | abstract class |
| Shared code across unrelated classes | trait |
| A "has a" relationship | composition (a property holding another object) |

Often the best design combines them: an interface defines the contract, a trait supplies a default implementation that classes may opt in to.

## Late static binding and constants

`static::` refers to the class that was actually called, which matters in inherited static methods, while `self::` always means the class where the code was written. Interface constants let a contract also publish fixed values, and since PHP 8.3 constants can be typed.

#### Example: An interface and two implementations

```php
<?php
declare(strict_types=1);

interface Notifier
{
    public function send(string $to, string $message): bool;
}

final class EmailNotifier implements Notifier
{
    public function send(string $to, string $message): bool
    {
        echo "EMAIL to $to: $message\n";
        return true;
    }
}

final class FakeNotifier implements Notifier
{
    /** @var list<string> */
    public array $sent = [];

    public function send(string $to, string $message): bool
    {
        $this->sent[] = "$to|$message";
        return true;
    }
}

final class OrderService
{
    public function __construct(private Notifier $notifier) {}

    public function place(string $customer, float $total): void
    {
        // ... save the order ...
        $this->notifier->send($customer, sprintf('Order of %.2f received', $total));
    }
}

(new OrderService(new EmailNotifier()))->place('asha@example.com', 49.9);

$fake = new FakeNotifier();
(new OrderService($fake))->place('test@example.com', 10);
echo count($fake->sent), ' message recorded: ', $fake->sent[0], "\n";
```

Expected output:

```text
EMAIL to asha@example.com: Order of 49.90 received
1 message recorded: test@example.com|Order of 10.00 received
```

`OrderService` depends only on `Notifier`. In production it gets the e-mail implementation; in a test it gets a fake that records messages instead of sending them. No line of `OrderService` changes.

#### Example: Built-in interfaces: Countable, IteratorAggregate, ArrayAccess

```php
<?php
declare(strict_types=1);

final class Basket implements Countable, IteratorAggregate, ArrayAccess
{
    private array $items = [];

    public function count(): int { return array_sum($this->items); }
    public function getIterator(): Iterator { return new ArrayIterator($this->items); }
    public function offsetExists(mixed $offset): bool { return isset($this->items[$offset]); }
    public function offsetGet(mixed $offset): mixed { return $this->items[$offset] ?? 0; }
    public function offsetSet(mixed $offset, mixed $value): void { $this->items[$offset] = $value; }
    public function offsetUnset(mixed $offset): void { unset($this->items[$offset]); }
}

$b = new Basket();
$b['apple'] = 3;
$b['pear'] = 2;
$b['apple'] = $b['apple'] + 1;
unset($b['pear']);
$b['plum'] = 5;

echo count($b), " pieces\n";
foreach ($b as $name => $qty) {
    echo "$name: $qty\n";
}
var_dump(isset($b['pear']), $b['pear']);
```

Expected output:

```text
9 pieces
apple: 4
plum: 5
bool(false)
int(0)
```

Implementing these interfaces lets an object behave like an array: `count()`, `foreach` and `$b['key']` all work. Reading the missing `pear` returns 0 because `offsetGet` supplies a default.

#### Example: Traits: reuse, conflict resolution and abstract methods

```php
<?php
declare(strict_types=1);

trait Timestamps
{
    private string $createdAt = '2026-01-01';
    public function createdAt(): string { return $this->createdAt; }
}

trait Greets
{
    public function hello(): string { return 'Hello from ' . $this->name(); }
    abstract protected function name(): string;      // the using class must provide it
}

trait Polite
{
    public function hello(): string { return 'Good day from ' . $this->name(); }
}

final class Customer
{
    use Timestamps;
    use Greets, Polite {
        Polite::hello insteadof Greets;        // resolve the name clash
        Greets::hello as casualHello;          // keep the other one under a new name
    }
    protected function name(): string { return 'Customer'; }
}

$c = new Customer();
echo $c->hello(), "\n", $c->casualHello(), "\n", $c->createdAt(), "\n";
var_dump(in_array('Timestamps', class_uses($c), true));
```

Expected output:

```text
Good day from Customer
Hello from Customer
2026-01-01
bool(true)
```

Both traits define `hello()`. `insteadof` selects the polite version and `as` keeps the casual one as `casualHello`. The abstract method `name()` forces the class to supply what the trait needs. `class_uses` lists the traits a class uses (it is not `instanceof`).

## Common mistakes

- Creating an interface for every class even when there is only one implementation and no need to replace it.
- Using traits to hide dependencies (a trait that reaches for global state) instead of passing objects in.
- Expecting `instanceof` to work with traits.
- Forgetting that all interface methods are `public`.
- Changing an interface that other code implements: every implementer must be updated, so keep interfaces small.
