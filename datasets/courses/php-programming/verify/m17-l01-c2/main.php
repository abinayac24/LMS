<?php
declare(strict_types=1);

enum Status: string
{
    case Open = 'open';
    case InProgress = 'in_progress';
    case Resolved = 'resolved';
    case Closed = 'closed';

    /** @return list<Status> */
    public function next(): array
    {
        return match ($this) {
            self::Open => [self::InProgress, self::Closed],
            self::InProgress => [self::Resolved, self::Open],
            self::Resolved => [self::Closed, self::InProgress],
            self::Closed => [],
        };
    }

    public function canMoveTo(self $to): bool
    {
        return in_array($to, $this->next(), true);
    }

    public function label(): string
    {
        return ucfirst(str_replace('_', ' ', $this->value));
    }
}

foreach (Status::cases() as $s) {
    echo str_pad($s->label(), 12), '-> ', $s->next() === [] ? '(final)' : implode(', ', array_map(fn (Status $n) => $n->label(), $s->next())), "\n";
}
var_dump(Status::Open->canMoveTo(Status::Resolved));
var_dump(Status::tryFrom('in_progress')?->canMoveTo(Status::Resolved));
var_dump(Status::tryFrom('deleted'));
