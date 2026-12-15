## Learning objectives

- Design a small domain model that uses an enum, an interface, a trait, an abstract class and readonly value objects.
- Justify each design choice in code comments and in the demonstration output.

## Context

A school library lends books, DVDs and e-books. Every item has an id and a title; each kind has its own loan period and late fee. Members borrow items and the system must prevent illegal actions. This assignment is about modelling: pick the construct that fits each requirement and keep the classes small.

## Assignment: Library domain model

Model a library with different item types, a loan status enum and a reusable audit trail.

### Requirements

1. `enum ItemStatus: string` with `Available`, `OnLoan`, `Lost` and a method `canBorrow()`.
2. `abstract class Item` with readonly `id` and `title`, a status, an abstract `loanDays(): int` and `lateFeePerDay(): float`, and a concrete `lateFee(int $daysLate): float`.
3. Concrete `Book` (21 days, 0.50 per day), `Dvd` (7 days, 2.00 per day) and `EBook` (14 days, no late fee).
4. `interface Auditable` and `trait RecordsAudit` that stores audit entries; use it in `Library`.
5. `Library::checkout(Item $item, string $member)` and `::giveBack(Item $item, int $daysKept)` enforce the status rules with exceptions and return the late fee on return.
6. Demonstrate a normal loan, a double checkout (error), and a late return.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct use of enum, abstract class and interface | 30 |
| Trait used appropriately | 10 |
| Business rules enforced with exceptions | 25 |
| Immutability with readonly where it fits | 10 |
| Demonstration output and code clarity | 25 |

### Hints

- Keep the late-fee rule in the abstract class and let subclasses supply only the numbers.
- The audit trail records strings such as `checkout:42:asha`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Library model reference solution

```php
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
```

Expected output:

```text
Refused: PHP Basics is on_loan
0.00 10.00
0.00
checkout:1:asha
checkout:2:ravi
return:1:20 days:fee 0.00
return:2:12 days:fee 10.00
checkout:3:asha
return:3:40 days:fee 0.00
```

The book is returned on time (20 of 21 days, no fee); the DVD is 5 days late at 2.00 per day; the e-book has no late fee even after 40 days. The audit trail was written by the trait and exposed through the interface.
