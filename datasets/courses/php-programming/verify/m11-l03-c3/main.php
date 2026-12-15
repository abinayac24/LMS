<?php
declare(strict_types=1);

interface HasLabel
{
    public function label(): string;
}

enum Priority: int implements HasLabel
{
    case Low = 1;
    case Normal = 5;
    case High = 10;

    public const DEFAULT = self::Normal;

    public function label(): string { return ucfirst(strtolower($this->name)) . " ({$this->value})"; }

    public static function fromScore(int $score): self
    {
        return match (true) {
            $score >= 8 => self::High,
            $score >= 4 => self::Normal,
            default => self::Low,
        };
    }
}

$labels = array_map(fn (Priority $p) => $p->label(), Priority::cases());
echo implode(', ', $labels), "\n";
echo Priority::fromScore(9)->label(), ' / ', Priority::DEFAULT->label(), "\n";

$upper = strtoupper(...);                  // first-class callable syntax
echo implode(' ', array_map($upper, ['low', 'normal'])), "\n";
$label = Priority::High->label(...);
echo $label(), "\n";
