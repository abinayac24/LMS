<?php
declare(strict_types=1);

class Product
{
    public string $name = '';
    public float $price = 0.0;
    public int $stock = 0;

    public function isInStock(): bool
    {
        return $this->stock > 0;
    }

    public function totalValue(): float
    {
        return $this->price * $this->stock;
    }

    public function describe(): string
    {
        $status = $this->isInStock() ? 'in stock' : 'sold out';
        return sprintf('%s: %.2f (%d, %s)', $this->name, $this->price, $this->stock, $status);
    }
}

$pen = new Product();
$pen->name = 'Pen';
$pen->price = 1.5;
$pen->stock = 40;

$lamp = new Product();
$lamp->name = 'Desk lamp';
$lamp->price = 24.99;

echo $pen->describe(), "\n";
echo $lamp->describe(), "\n";
printf("Stock value of pens: %.2f\n", $pen->totalValue());
var_dump($pen instanceof Product);
