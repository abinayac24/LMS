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
