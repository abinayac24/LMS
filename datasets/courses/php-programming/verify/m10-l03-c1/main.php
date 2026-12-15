<?php
declare(strict_types=1);

class Order
{
    public const STATUS_NEW = 'new';
    public const STATUS_PAID = 'paid';
    private const TAX_RATE = 0.2;

    private static int $nextId = 1;
    private static int $created = 0;

    public readonly int $id;
    public string $status = self::STATUS_NEW;

    public function __construct(public readonly float $net)
    {
        $this->id = self::$nextId++;
        self::$created++;
    }

    public function gross(): float
    {
        return round($this->net * (1 + self::TAX_RATE), 2);
    }

    public static function created(): int
    {
        return self::$created;
    }

    public static function fromCents(int $cents): self
    {
        return new self($cents / 100);
    }
}

$a = new Order(10.0);
$b = Order::fromCents(2550);
$b->status = Order::STATUS_PAID;

printf("Order %d: net %.2f gross %.2f (%s)\n", $a->id, $a->net, $a->gross(), $a->status);
printf("Order %d: net %.2f gross %.2f (%s)\n", $b->id, $b->net, $b->gross(), $b->status);
echo 'Orders created: ', Order::created(), "\n";
