<?php
declare(strict_types=1);

enum Status: string
{
    case Pending = 'pending';
    case Shipped = 'shipped';
    case Delivered = 'delivered';
    case Cancelled = 'cancelled';

    public function label(): string
    {
        return match ($this) {
            self::Pending => 'Waiting for dispatch',
            self::Shipped => 'On the way',
            self::Delivered => 'Delivered',
            self::Cancelled => 'Cancelled',
        };
    }

    public function isFinal(): bool
    {
        return in_array($this, [self::Delivered, self::Cancelled], true);
    }

    /** @return list<self> */
    public function next(): array
    {
        return match ($this) {
            self::Pending => [self::Shipped, self::Cancelled],
            self::Shipped => [self::Delivered],
            default => [],
        };
    }
}

foreach (Status::cases() as $s) {
    printf("%-10s %-22s final=%s next=%s\n", $s->value, $s->label(), $s->isFinal() ? 'yes' : 'no',
        implode(',', array_map(fn (Status $n) => $n->name, $s->next())) ?: '-');
}
var_dump(Status::tryFrom('shipped'), Status::tryFrom('lost'));
try {
    Status::from('lost');
} catch (ValueError $e) {
    echo $e->getMessage(), "\n";
}
