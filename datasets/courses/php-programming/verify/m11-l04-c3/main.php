<?php
declare(strict_types=1);

enum OrderState: string
{
    case New = 'new';
    case Paid = 'paid';
    case Packed = 'packed';
    case Shipped = 'shipped';
    case Cancelled = 'cancelled';

    /** @return list<self> */
    public function allowed(): array
    {
        return match ($this) {
            self::New => [self::Paid, self::Cancelled],
            self::Paid => [self::Packed, self::Cancelled],
            self::Packed => [self::Shipped],
            self::Shipped, self::Cancelled => [],
        };
    }

    public function canMoveTo(self $to): bool { return in_array($to, $this->allowed(), true); }
}

final class Order
{
    private array $history = [];
    public function __construct(private OrderState $state = OrderState::New) { $this->history[] = $state->value; }

    public function moveTo(OrderState $to): void
    {
        if (!$this->state->canMoveTo($to)) {
            throw new LogicException("Cannot go from {$this->state->value} to {$to->value}");
        }
        $this->state = $to;
        $this->history[] = $to->value;
    }

    public function history(): string { return implode(' > ', $this->history); }
}

$o = new Order();
$o->moveTo(OrderState::Paid);
$o->moveTo(OrderState::Packed);
try {
    $o->moveTo(OrderState::Cancelled);
} catch (LogicException $e) {
    echo $e->getMessage(), "\n";
}
$o->moveTo(OrderState::Shipped);
echo $o->history(), "\n";
