<?php
declare(strict_types=1);

interface Logger
{
    public function log(string $level, string $message, array $context = []): void;
}

final class MemoryLogger implements Logger
{
    /** @var list<string> */
    public array $lines = [];

    public function log(string $level, string $message, array $context = []): void
    {
        $replace = [];
        foreach ($context as $key => $value) {
            $replace['{' . $key . '}'] = is_scalar($value) ? (string) $value : json_encode($value);
        }
        $this->lines[] = sprintf('[%s] %s', strtoupper($level), strtr($message, $replace));
    }
}

final class PaymentService
{
    public function __construct(private Logger $log) {}

    public function charge(int $orderId, float $amount): bool
    {
        $this->log->log('info', 'Charging order {order} for {amount}', ['order' => $orderId, 'amount' => $amount]);
        if ($amount > 5000) {
            $this->log->log('warning', 'Order {order} exceeds the limit', ['order' => $orderId]);
            return false;
        }
        return true;
    }
}

$logger = new MemoryLogger();
$svc = new PaymentService($logger);
$svc->charge(101, 250.0);
$svc->charge(102, 9000.0);
echo implode("\n", $logger->lines), "\n";
