<?php
declare(strict_types=1);

class OrderException extends RuntimeException {}
final class InvalidOrder extends OrderException {}
final class OutOfStock extends OrderException
{
    public function __construct(public readonly string $sku, public readonly int $available)
    {
        parent::__construct("Out of stock: $sku (only $available left)");
    }
}
final class PaymentDeclined extends OrderException {}

final class PaymentGateway
{
    private array $failuresLeft;
    public function __construct(array $failFirstAttempts = []) { $this->failuresLeft = $failFirstAttempts; }
    public function charge(int $orderId, float $amount): void
    {
        if (($this->failuresLeft[$orderId] ?? 0) > 0) {
            $this->failuresLeft[$orderId]--;
            throw new PaymentDeclined("Gateway timeout for order $orderId");
        }
    }
}

function validate(array $o): void
{
    if (!isset($o['id'], $o['sku'], $o['qty'], $o['price']) || $o['qty'] < 1 || $o['price'] <= 0) {
        throw new InvalidOrder('Order ' . ($o['id'] ?? '?') . ' is incomplete or invalid');
    }
}

function process(array $o, array &$stock, PaymentGateway $gw): string
{
    validate($o);
    $available = $stock[$o['sku']] ?? 0;
    if ($available < $o['qty']) {
        throw new OutOfStock($o['sku'], $available);
    }
    $stock[$o['sku']] -= $o['qty'];                        // reserve
    $total = $o['qty'] * $o['price'];
    try {
        for ($attempt = 1; ; $attempt++) {
            try {
                $gw->charge($o['id'], $total);
                return sprintf('Order %d confirmed: %d x %s = %.2f (attempt %d)', $o['id'], $o['qty'], $o['sku'], $total, $attempt);
            } catch (PaymentDeclined $e) {
                if ($attempt >= 2) { throw $e; }
            }
        }
    } catch (PaymentDeclined $e) {
        $stock[$o['sku']] += $o['qty'];                    // give the reservation back
        throw $e;
    }
}

$stock = ['PEN' => 10, 'BOOK' => 2];
$gateway = new PaymentGateway([3 => 1, 4 => 5]);
$orders = [
    ['id' => 1, 'sku' => 'PEN', 'qty' => 4, 'price' => 1.5],
    ['id' => 2, 'sku' => 'BOOK', 'qty' => 5, 'price' => 12.0],
    ['id' => 3, 'sku' => 'BOOK', 'qty' => 1, 'price' => 12.0],
    ['id' => 4, 'sku' => 'PEN', 'qty' => 2, 'price' => 1.5],
    ['id' => 5, 'sku' => 'PEN', 'qty' => 0, 'price' => 1.5],
];
$report = [];
foreach ($orders as $order) {
    try {
        $report[] = process($order, $stock, $gateway);
    } catch (OrderException $e) {
        $report[] = 'FAILED ' . get_class($e) . ': ' . $e->getMessage();
    }
}
echo implode("\n", $report), "\n";
echo 'stock: ', json_encode($stock), "\n";
