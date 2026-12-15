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

#### Example: Extending a class and calling the parent

```php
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
```

Expected output:

```text
Person Zed
Person Ravi, salary 50000.00
Person Asha, salary 90000.00, manages 2
bool(true)
bool(true)
bool(false)
```

Each level adds to the description by calling `parent::describe()`. A `Manager` is also an `Employee` and a `Person`, so `instanceof` is true for all three, but a plain `Person` is not an `Employee`. `#[\Override]` would fail at compile time if a method name were misspelt.

#### Example: Abstract class and polymorphism

```php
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
```

Expected output:

```text
Circle with area 12.57
Rectangle with area 13.50
Circle with area 0.79
total area 26.85
Error: Cannot instantiate abstract class Shape
```

The loop never asks which kind of shape it has: `area()` resolves to the right class at run time. `static::class` gives the real class name. Instantiating the abstract class raises an `Error`.

#### Example: Template method: the parent defines the algorithm

```php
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
```

Expected output:

```text
name,score
Asha,91
Ravi,78
(2 rows)

SCORES
Asha    91
Ravi    78
total: 2
```

`render` is `final`: the sequence header, lines, footer cannot be changed. Subclasses supply the pieces; `TextReport` also overrides the optional `footer`.

## Common mistakes

- Using inheritance only to reuse code between unrelated classes (choose composition).
- Forgetting to call `parent::__construct()`.
- Overriding with an incompatible signature (a fatal error).
- Making everything `protected` so subclasses depend on the parent's internals.
- Deep inheritance chains that nobody can follow; keep hierarchies shallow.
