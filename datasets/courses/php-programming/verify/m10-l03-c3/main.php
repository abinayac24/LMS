<?php
declare(strict_types=1);

class Settings
{
    private array $values = [];

    public function __get(string $name): mixed
    {
        return $this->values[$name] ?? null;
    }

    public function __set(string $name, mixed $value): void
    {
        echo "setting $name\n";
        $this->values[$name] = $value;
    }

    public function __isset(string $name): bool
    {
        return isset($this->values[$name]);
    }
}

class Address
{
    public function __construct(public string $city)
    {
    }
}

class Customer
{
    public function __construct(public string $name, public Address $address)
    {
    }

    public function __clone(): void
    {
        $this->address = clone $this->address;
    }
}

$s = new Settings();
$s->theme = 'dark';
echo 'theme = ', $s->theme, "\n";
var_dump(isset($s->language));

$original = new Customer('Ravi', new Address('Pune'));
$copy = clone $original;
$copy->name = 'Ravi (copy)';
$copy->address->city = 'Mumbai';
echo $original->name, ' lives in ', $original->address->city, "\n";
echo $copy->name, ' lives in ', $copy->address->city, "\n";
