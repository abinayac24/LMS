<?php
declare(strict_types=1);

enum PaymentType: string
{
    case Card = 'card';
    case Upi = 'upi';
    case Cod = 'cod';
}

interface PaymentMethod
{
    public function type(): PaymentType;
    public function fee(float $amount): float;
    public function validate(array $details): bool;
}

final class Card implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Card; }
    public function fee(float $amount): float { return round($amount * 0.02, 2); }
    public function validate(array $d): bool { return preg_match('/^\d{16}$/', $d['number'] ?? '') === 1; }
}
final class Upi implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Upi; }
    public function fee(float $amount): float { return 0.0; }
    public function validate(array $d): bool { return preg_match('/^[\w.\-]+@[\w]+$/', $d['id'] ?? '') === 1; }
}
final class Cod implements PaymentMethod
{
    public function type(): PaymentType { return PaymentType::Cod; }
    public function fee(float $amount): float { return 40.0; }
    public function validate(array $d): bool { return true; }
}

function checkout(PaymentMethod $m, float $amount, array $details): string
{
    if (!$m->validate($details)) {
        return $m->type()->value . ': invalid details';
    }
    return sprintf('%s: pay %.2f (fee %.2f)', $m->type()->value, $amount + $m->fee($amount), $m->fee($amount));
}

echo checkout(new Card(), 1000, ['number' => '4111111111111111']), "\n";
echo checkout(new Card(), 1000, ['number' => '41']), "\n";
echo checkout(new Upi(), 1000, ['id' => 'asha@bank']), "\n";
echo checkout(new Cod(), 1000, []), "\n";
