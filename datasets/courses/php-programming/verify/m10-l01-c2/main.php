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
