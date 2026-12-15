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
