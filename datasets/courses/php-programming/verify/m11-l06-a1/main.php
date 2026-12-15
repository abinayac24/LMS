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
