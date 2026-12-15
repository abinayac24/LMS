## Learning objectives

- Design an exception hierarchy and use it to build a resilient processing pipeline.
- Separate user-facing messages from developer-facing diagnostics and log both appropriately.

## Context

An online shop processes a batch of orders. Some orders are invalid, some items are out of stock, and the payment gateway sometimes fails temporarily. One bad order must never stop the batch, and every outcome must be explained in a report. The exercise tests your ability to choose between exceptions and return values, and to place `try/catch` where the information is needed.

## Assignment: Resilient order processor

Build a processor that handles a batch of orders and produces a report with one line per order.

### Requirements

1. Create `OrderException` (base, extends `RuntimeException`) with `InvalidOrder`, `OutOfStock` (carries the SKU and available quantity) and `PaymentDeclined` (a temporary failure).
2. `process(array $order, array &$stock, PaymentGateway $gw): string` validates the order, reserves stock, charges the gateway and returns a confirmation text.
3. If payment fails, the reserved stock must be restored (`finally` or catch with rollback logic).
4. A fake `PaymentGateway` fails the first attempt for one specific order to show a retry with at most 2 attempts.
5. The batch loop catches `OrderException` per order, logs a line with `error_log`-style output collected in an array, and continues.
6. Print the final report and the remaining stock.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Exception hierarchy and context | 20 |
| Stock restored on payment failure | 25 |
| Retry for temporary failures only | 20 |
| Batch continues after failures | 20 |
| Report clarity and code quality | 15 |

### Hints

- Reserve stock first, then charge; restore stock in the `catch` that handles the final payment failure.
- Only retry `PaymentDeclined`; an `OutOfStock` will not fix itself.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Order processor reference solution

```php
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
```

Expected output:

```text
Order 1 confirmed: 4 x PEN = 6.00 (attempt 1)
FAILED OutOfStock: Out of stock: BOOK (only 2 left)
Order 3 confirmed: 1 x BOOK = 12.00 (attempt 2)
FAILED PaymentDeclined: Gateway timeout for order 4
FAILED InvalidOrder: Order 5 is incomplete or invalid
stock: {"PEN":6,"BOOK":1}
```

Order 3 fails once and succeeds on the second attempt. Order 4 fails both attempts and its reserved pens are returned. Order 2 is out of stock and order 5 is invalid; neither stops the batch.
