"""PHP-101 Module 11: Inheritance, interfaces, traits and enums."""

from h import A, C, L, MOD, Q, links

L1 = L("Inheritance, Abstract Classes and Polymorphism", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- extend a class with `extends` and reuse or override its behaviour,
- call the parent implementation with `parent::` and protect rules with `final`,
- declare abstract classes and abstract methods that force subclasses to implement behaviour,
- use polymorphism: one call, different behaviour depending on the object,
- explain when composition is a better choice than inheritance.

## Inheritance

A class can **extend** another class and receive its non-private properties and methods. The subclass is a more specific version of the parent (an `Employee` *is a* `Person`). It can add members and **override** inherited methods by declaring a method with the same name and a compatible signature. Inside the override, `parent::method()` calls the parent version, which is how a subclass extends behaviour instead of replacing it. Constructors work the same way: a subclass constructor must call `parent::__construct(...)` explicitly when the parent needs initialising.

Visibility controls the contract. `public` members are available to everyone, `protected` ones to the class and its subclasses, and `private` ones only to the class that declares them. Prefer `protected` or `private` for state and expose behaviour through methods.

Two keywords restrict change: `final` on a method forbids overriding, and `final` on a class forbids extending. Use them for code whose correctness depends on not being altered (security checks, value objects). PHP supports **single inheritance** only, a class has exactly one parent, which is why interfaces and traits (next lesson) exist.

## Abstract classes

An **abstract class** cannot be instantiated; it is a partial blueprint. It can contain normal methods, properties and **abstract methods** that have no body and must be implemented by every concrete subclass. Use it when subclasses share real code and also must supply a missing piece, as in the *template method* pattern: the parent defines the algorithm and calls an abstract hook that each child fills in.

## Polymorphism

When code calls `$shape->area()`, PHP runs the implementation belonging to the actual object, whether it is a circle or a rectangle. The calling code needs no `if` or `switch` on the type, so adding a new shape does not change it. This is the main reason to use inheritance: to write code against the parent type and let the objects decide. The `instanceof` operator tests the type when you really need to know it.

## Composition over inheritance

Inheritance creates a tight, permanent link: a change in the parent can break every child. If the relationship is "has a" rather than "is a" (a `Car` has an `Engine`), put the other object in a property and delegate to it. Choose inheritance for true subtype relationships and composition for reuse of behaviour.

## Typed overrides

PHP checks that an override is compatible: parameter types may be widened (contravariance) and return types narrowed (covariance). Use the `#[\Override]` attribute (PHP 8.3) to make the compiler verify that a method really overrides something, catching typos in method names.
""", code=[
    C("Extending a class and calling the parent", r"""
<?php
declare(strict_types=1);

class Person
{
    public function __construct(protected string $name) {}

    public function describe(): string
    {
        return "Person {$this->name}";
    }
}

class Employee extends Person
{
    public function __construct(string $name, private float $salary)
    {
        parent::__construct($name);
    }

    #[\Override]
    public function describe(): string
    {
        return parent::describe() . sprintf(', salary %.2f', $this->salary);
    }
}

final class Manager extends Employee
{
    private array $team = [];

    public function add(Person $p): void { $this->team[] = $p; }

    #[\Override]
    public function describe(): string
    {
        return parent::describe() . ', manages ' . count($this->team);
    }
}

$m = new Manager('Asha', 90000);
$m->add(new Employee('Ravi', 50000));
$m->add(new Person('Guest'));
echo (new Person('Zed'))->describe(), "\n", (new Employee('Ravi', 50000))->describe(), "\n", $m->describe(), "\n";
var_dump($m instanceof Person, $m instanceof Employee, (new Person('x')) instanceof Employee);
""", r"""
Person Zed
Person Ravi, salary 50000.00
Person Asha, salary 90000.00, manages 2
bool(true)
bool(true)
bool(false)
""", "Each level adds to the description by calling `parent::describe()`. A `Manager` is also an `Employee` and a `Person`, so `instanceof` is true for all three, but a plain `Person` is not an `Employee`. `#[\\Override]` would fail at compile time if a method name were misspelt."),
    C("Abstract class and polymorphism", r"""
<?php
declare(strict_types=1);

abstract class Shape
{
    abstract public function area(): float;

    public function describe(): string
    {
        return sprintf('%s with area %.2f', static::class, $this->area());
    }
}

final class Circle extends Shape
{
    public function __construct(private float $r) {}
    public function area(): float { return M_PI * $this->r ** 2; }
}

final class Rectangle extends Shape
{
    public function __construct(private float $w, private float $h) {}
    public function area(): float { return $this->w * $this->h; }
}

$shapes = [new Circle(2), new Rectangle(3, 4.5), new Circle(0.5)];
$total = 0.0;
foreach ($shapes as $s) {
    echo $s->describe(), "\n";
    $total += $s->area();
}
printf("total area %.2f\n", $total);

try {
    $x = new Shape();
} catch (Error $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}
""", r"""
Circle with area 12.57
Rectangle with area 13.50
Circle with area 0.79
total area 26.85
Error: Cannot instantiate abstract class Shape
""", "The loop never asks which kind of shape it has: `area()` resolves to the right class at run time. `static::class` gives the real class name. Instantiating the abstract class raises an `Error`."),
    C("Template method: the parent defines the algorithm", r"""
<?php
declare(strict_types=1);

abstract class Report
{
    final public function render(array $rows): string
    {
        $out = $this->header() . "\n";
        foreach ($rows as $row) {
            $out .= $this->line($row) . "\n";
        }
        return $out . $this->footer(count($rows));
    }

    abstract protected function header(): string;
    abstract protected function line(array $row): string;

    protected function footer(int $n): string { return "($n rows)"; }
}

final class CsvReport extends Report
{
    protected function header(): string { return 'name,score'; }
    protected function line(array $row): string { return $row['name'] . ',' . $row['score']; }
}

final class TextReport extends Report
{
    protected function header(): string { return strtoupper('scores'); }
    protected function line(array $row): string { return sprintf('%-6s %3d', $row['name'], $row['score']); }
    protected function footer(int $n): string { return "total: $n"; }
}

$rows = [['name' => 'Asha', 'score' => 91], ['name' => 'Ravi', 'score' => 78]];
echo (new CsvReport())->render($rows), "\n\n", (new TextReport())->render($rows), "\n";
""", r"""
name,score
Asha,91
Ravi,78
(2 rows)

SCORES
Asha    91
Ravi    78
total: 2
""", "`render` is `final`: the sequence header, lines, footer cannot be changed. Subclasses supply the pieces; `TextReport` also overrides the optional `footer`."),
], after=r"""
## Common mistakes

- Using inheritance only to reuse code between unrelated classes (choose composition).
- Forgetting to call `parent::__construct()`.
- Overriding with an incompatible signature (a fatal error).
- Making everything `protected` so subclasses depend on the parent's internals.
- Deep inheritance chains that nobody can follow; keep hierarchies shallow.
""", links=links("inheritance", "abstract", "oop"))

L2 = L("Interfaces and Traits", 45, r"""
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
""", code=[
    C("An interface and two implementations", r"""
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
""", r"""
EMAIL to asha@example.com: Order of 49.90 received
1 message recorded: test@example.com|Order of 10.00 received
""", "`OrderService` depends only on `Notifier`. In production it gets the e-mail implementation; in a test it gets a fake that records messages instead of sending them. No line of `OrderService` changes."),
    C("Built-in interfaces: Countable, IteratorAggregate, ArrayAccess", r"""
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
""", r"""
9 pieces
apple: 4
plum: 5
bool(false)
int(0)
""", "Implementing these interfaces lets an object behave like an array: `count()`, `foreach` and `$b['key']` all work. Reading the missing `pear` returns 0 because `offsetGet` supplies a default."),
    C("Traits: reuse, conflict resolution and abstract methods", r"""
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
""", r"""
Good day from Customer
Hello from Customer
2026-01-01
bool(true)
""", "Both traits define `hello()`. `insteadof` selects the polite version and `as` keeps the casual one as `casualHello`. The abstract method `name()` forces the class to supply what the trait needs. `class_uses` lists the traits a class uses (it is not `instanceof`)."),
], after=r"""
## Common mistakes

- Creating an interface for every class even when there is only one implementation and no need to replace it.
- Using traits to hide dependencies (a trait that reaches for global state) instead of passing objects in.
- Expecting `instanceof` to work with traits.
- Forgetting that all interface methods are `public`.
- Changing an interface that other code implements: every implementer must be updated, so keep interfaces small.
""", links=links("interfaces", "traits", "oop"))

L3 = L("Enums, Readonly Properties and Modern Class Features", 40, r"""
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
""", code=[
    C("Backed enum with methods and match", r"""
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
""", r"""
pending    Waiting for dispatch   final=no next=Shipped,Cancelled
shipped    On the way             final=no next=Delivered
delivered  Delivered              final=yes next=-
cancelled  Cancelled              final=yes next=-
enum(Status::Shipped)
NULL
"lost" is not a valid backing value for enum Status
""", "Each case carries its stored value (`->value`) and its identifier (`->name`). `match` returns the label, and `tryFrom` is the safe way to convert untrusted input; `from` throws `ValueError`."),
    C("Readonly value object with withers", r"""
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
""", r"""
INR 25.00
Cannot modify readonly property Money::$cents
Currency mismatch
""", "The properties are set once in the promoted constructor. Writing to a `readonly` property raises an `Error`; `add` returns a new object instead of changing the old one. Money is stored in integer cents to avoid floating-point rounding."),
    C("Enum implementing an interface and first-class callables", r"""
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
""", r"""
Low (1), Normal (5), High (10)
High (10) / Normal (5)
LOW NORMAL
High (10)
""", "An enum can implement an interface, define constants and static factories. `match (true)` evaluates conditions in order. `strtoupper(...)` and `Priority::High->label(...)` turn functions and methods into `Closure` objects."),
], after=r"""
## Common mistakes

- Comparing enum cases with `==` against their string values (compare with the case, or use `->value`).
- Calling `from()` on untrusted input without handling `ValueError` (use `tryFrom`).
- Adding a `default` arm to a `match` over an enum, which defeats the exhaustiveness check.
- Trying to modify a `readonly` property after construction, or cloning and changing it (use a new object).
- Using `float` for money; store integer minor units.
""", links=links("enums", "match", "declarations"))

practice = L("Practice: Inheritance, Interfaces, Traits and Enums Exercises", 60, r"""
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
""", code=[
    C("B1/B2 solution", r"""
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
""", r"""
Woof Meow Woof
Friday: weekday
Saturday: weekend
Sunday: weekend
""", "The variadic `Animal ...$animals` accepts any number of animals; each is called polymorphically."),
    C("I1/I2 solution", r"""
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
""", r"""
Percentage: 1020
FixedAmount: 700
FixedAmount: 0
NoDiscount: 1200
80
created,paid | registered
""", "The cart works with any `Discount`; `new NoDiscount()` is a default parameter value (`new` in initialisers, PHP 8.1). The trait gives two unrelated classes the same event list."),
    C("A1 solution: order state machine with an enum", r"""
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
""", r"""
Cannot go from packed to cancelled
new > paid > packed > shipped
""", "The legal transitions live in the enum, in one `match`. The order refuses an illegal move with a `LogicException`; an order that is packed can no longer be cancelled."),
    C("Scenario solution: payment methods", r"""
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
""", r"""
card: pay 1020.00 (fee 20.00)
card: invalid details
upi: pay 1000.00 (fee 0.00)
cod: pay 1040.00 (fee 40.00)
""", "`checkout` knows only the interface, so a new payment method needs a new class and no change to the checkout code. The enum identifies the method for storage and display."),
])

quiz = L("Quiz: Inheritance, Interfaces, Traits and Enums", 20, r"""
## Learning objectives

- Check your understanding of object-oriented design features in PHP 8.
- Justify which construct to choose for a given design problem.
""", quiz=[
    Q("mcq", "How many parent classes can a PHP class extend?", 0,
      "PHP has single inheritance; interfaces and traits provide the flexibility around it.",
      options=["One", "Two", "Any number", "None"]),
    Q("truefalse", "An abstract class can be instantiated if all its methods have bodies.", False,
      "A class declared `abstract` can never be instantiated, regardless of its methods."),
    Q("mcq", "Which construct is best for a contract that two unrelated classes must fulfil?", 1,
      "An interface describes the contract without forcing a common parent.",
      options=["Abstract class", "Interface", "Trait", "Final class"]),
    Q("output", "What does this print?", "B",
      "`match` compares strictly and returns the matching arm's value.",
      code="enum E: int { case A = 1; case B = 2; }\necho match (E::from(2)) { E::A => 'A', E::B => 'B' };"),
    Q("multi", "Which statements about traits are true?", [0, 2],
      "A trait's methods are copied into the using class and conflicts are resolved with `insteadof`/`as`. A trait cannot be instantiated and is not a type for `instanceof`.",
      options=["They can be combined in one class", "They can be instantiated with new", "Name conflicts are resolved with insteadof", "They can be used with instanceof"]),
    Q("fill", "To convert user input to an enum without exceptions use `Status::___($input)`.", "tryFrom",
      "`tryFrom` returns `null` for an unknown value; `from` throws a `ValueError`."),
    Q("debug", "This code fails with an error. Why?", "A `readonly` property cannot be modified after it has been initialised.",
      "Create a new object with the new value instead.",
      code="final class P { public function __construct(public readonly int $x) {} }\n$p = new P(1);\n$p->x = 2;"),
    Q("short", "What is the benefit of type-hinting an interface instead of a concrete class?", "Callers can pass any implementation, which allows replacing and testing the dependency.",
      "The code depends on the contract, not on one implementation."),
    Q("truefalse", "A `final` method can be overridden by a subclass.", False,
      "`final` forbids overriding (and on a class forbids extending)."),
])

assignment = L("Assignment: Library Management Domain Model", 60, r"""
## Learning objectives

- Design a small domain model that uses an enum, an interface, a trait, an abstract class and readonly value objects.
- Justify each design choice in code comments and in the demonstration output.

## Context

A school library lends books, DVDs and e-books. Every item has an id and a title; each kind has its own loan period and late fee. Members borrow items and the system must prevent illegal actions. This assignment is about modelling: pick the construct that fits each requirement and keep the classes small.
""", assignment=A(
    "Library domain model",
    r"""
Model a library with different item types, a loan status enum and a reusable audit trail.
""",
    [
        "`enum ItemStatus: string` with `Available`, `OnLoan`, `Lost` and a method `canBorrow()`.",
        "`abstract class Item` with readonly `id` and `title`, a status, an abstract `loanDays(): int` and `lateFeePerDay(): float`, and a concrete `lateFee(int $daysLate): float`.",
        "Concrete `Book` (21 days, 0.50 per day), `Dvd` (7 days, 2.00 per day) and `EBook` (14 days, no late fee).",
        "`interface Auditable` and `trait RecordsAudit` that stores audit entries; use it in `Library`.",
        "`Library::checkout(Item $item, string $member)` and `::giveBack(Item $item, int $daysKept)` enforce the status rules with exceptions and return the late fee on return.",
        "Demonstrate a normal loan, a double checkout (error), and a late return.",
    ],
    [("Correct use of enum, abstract class and interface", 30), ("Trait used appropriately", 10), ("Business rules enforced with exceptions", 25),
     ("Immutability with readonly where it fits", 10), ("Demonstration output and code clarity", 25)],
    ["Keep the late-fee rule in the abstract class and let subclasses supply only the numbers.",
     "The audit trail records strings such as `checkout:42:asha`."],
    C("Library model reference solution", r"""
<?php
declare(strict_types=1);

enum ItemStatus: string
{
    case Available = 'available';
    case OnLoan = 'on_loan';
    case Lost = 'lost';

    public function canBorrow(): bool { return $this === self::Available; }
}

interface Auditable
{
    /** @return list<string> */
    public function auditTrail(): array;
}

trait RecordsAudit
{
    private array $audit = [];
    protected function record(string $entry): void { $this->audit[] = $entry; }
    public function auditTrail(): array { return $this->audit; }
}

abstract class Item
{
    public ItemStatus $status = ItemStatus::Available;

    public function __construct(public readonly int $id, public readonly string $title) {}

    abstract public function loanDays(): int;
    abstract protected function lateFeePerDay(): float;

    final public function lateFee(int $daysKept): float
    {
        return max(0, $daysKept - $this->loanDays()) * $this->lateFeePerDay();
    }
}

final class Book extends Item
{
    public function loanDays(): int { return 21; }
    protected function lateFeePerDay(): float { return 0.50; }
}
final class Dvd extends Item
{
    public function loanDays(): int { return 7; }
    protected function lateFeePerDay(): float { return 2.00; }
}
final class EBook extends Item
{
    public function loanDays(): int { return 14; }
    protected function lateFeePerDay(): float { return 0.0; }
}

final class Library implements Auditable
{
    use RecordsAudit;

    public function checkout(Item $item, string $member): void
    {
        if (!$item->status->canBorrow()) {
            throw new LogicException("{$item->title} is {$item->status->value}");
        }
        $item->status = ItemStatus::OnLoan;
        $this->record("checkout:{$item->id}:$member");
    }

    public function giveBack(Item $item, int $daysKept): float
    {
        if ($item->status !== ItemStatus::OnLoan) {
            throw new LogicException("{$item->title} was not on loan");
        }
        $item->status = ItemStatus::Available;
        $fee = $item->lateFee($daysKept);
        $this->record(sprintf('return:%d:%d days:fee %.2f', $item->id, $daysKept, $fee));
        return $fee;
    }
}

$lib = new Library();
$book = new Book(1, 'PHP Basics');
$dvd = new Dvd(2, 'Web Documentary');
$ebook = new EBook(3, 'Modern PHP');

$lib->checkout($book, 'asha');
$lib->checkout($dvd, 'ravi');
try {
    $lib->checkout($book, 'meera');
} catch (LogicException $e) {
    echo 'Refused: ', $e->getMessage(), "\n";
}
printf("%.2f %.2f\n", $lib->giveBack($book, 20), $lib->giveBack($dvd, 12));
$lib->checkout($ebook, 'asha');
printf("%.2f\n", $lib->giveBack($ebook, 40));
echo implode("\n", $lib->auditTrail()), "\n";
""", r"""
Refused: PHP Basics is on_loan
0.00 10.00
0.00
checkout:1:asha
checkout:2:ravi
return:1:20 days:fee 0.00
return:2:12 days:fee 10.00
checkout:3:asha
return:3:40 days:fee 0.00
""", "The book is returned on time (20 of 21 days, no fee); the DVD is 5 days late at 2.00 per day; the e-book has no late fee even after 40 days. The audit trail was written by the trait and exposed through the interface."),
))

MODULE = MOD("Inheritance, Interfaces, Traits and Enums",
             "Extending classes, abstract classes and polymorphism, interfaces for contracts, traits for reuse, and PHP 8 enums, readonly value objects and modern class features.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Object-oriented design",
             concepts_desc="Inheritance, interfaces, traits and enums with runnable examples.")
