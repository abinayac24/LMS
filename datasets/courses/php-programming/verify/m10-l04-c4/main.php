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
