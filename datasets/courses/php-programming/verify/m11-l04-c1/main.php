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
