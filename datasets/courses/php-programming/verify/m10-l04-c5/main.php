<?php
declare(strict_types=1);

class Member
{
    public const MAX_LOANS = 2;
    private int $loans = 0;

    public function __construct(public readonly string $name)
    {
    }

    public function canBorrow(): bool
    {
        return $this->loans < self::MAX_LOANS;
    }

    public function borrowed(): void
    {
        $this->loans++;
    }

    public function returned(): void
    {
        $this->loans--;
    }
}

class Book
{
    private ?Member $borrowedBy = null;

    public function __construct(public readonly string $isbn, public readonly string $title)
    {
    }

    public function lendTo(Member $m): string
    {
        if ($this->borrowedBy !== null) {
            return "{$this->title} is already lent to {$this->borrowedBy->name}";
        }
        if (!$m->canBorrow()) {
            return "{$m->name} has reached the limit of " . Member::MAX_LOANS . ' loans';
        }
        $this->borrowedBy = $m;
        $m->borrowed();
        return "{$m->name} borrowed {$this->title}";
    }

    public function giveBack(): string
    {
        if ($this->borrowedBy === null) {
            return "{$this->title} was not lent";
        }
        $name = $this->borrowedBy->name;
        $this->borrowedBy->returned();
        $this->borrowedBy = null;
        return "$name returned {$this->title}";
    }
}

$asha = new Member('Asha');
$ben = new Member('Ben');
$dune = new Book('978-0441013593', 'Dune');
$emma = new Book('978-0141439587', 'Emma');
$ulysses = new Book('978-0199535675', 'Ulysses');

echo $dune->lendTo($asha), "\n";
echo $emma->lendTo($asha), "\n";
echo $ulysses->lendTo($asha), "\n";
echo $dune->lendTo($ben), "\n";
echo $dune->giveBack(), "\n";
echo $dune->lendTo($ben), "\n";
echo $ulysses->lendTo($asha), "\n";
