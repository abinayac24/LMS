<?php
declare(strict_types=1);

final class Temperature
{
    public const ABSOLUTE_ZERO_C = -273.15;

    private function __construct(public readonly float $celsius)
    {
        if ($celsius < self::ABSOLUTE_ZERO_C) {
            throw new InvalidArgumentException("Below absolute zero: $celsius C");
        }
    }

    public static function fromCelsius(float $c): self
    {
        return new self($c);
    }

    public static function fromFahrenheit(float $f): self
    {
        return new self(($f - 32) * 5 / 9);
    }

    public function celsius(): float
    {
        return $this->celsius;
    }

    public function fahrenheit(): float
    {
        return $this->celsius * 9 / 5 + 32;
    }

    public function add(float $deltaC): self
    {
        return new self($this->celsius + $deltaC);
    }

    public function equals(Temperature $o): bool
    {
        return abs($this->celsius - $o->celsius) < 0.001;
    }
}

$body = Temperature::fromFahrenheit(98.6);
printf("98.6 F = %.1f C\n", $body->celsius());
$water = Temperature::fromCelsius(100);
printf("100 C = %.1f F\n", $water->fahrenheit());
$warmer = $body->add(1.5);
printf("Fever check: %.1f C (original still %.1f C)\n", $warmer->celsius(), $body->celsius());
var_dump($body->equals(Temperature::fromCelsius(37)));

try {
    Temperature::fromCelsius(-300);
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
