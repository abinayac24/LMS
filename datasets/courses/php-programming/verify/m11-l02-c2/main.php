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
