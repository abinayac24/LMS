<?php
declare(strict_types=1);

interface Notifier
{
    public function send(string $to, string $message): bool;
}

final class EmailNotifier implements Notifier
{
    public function send(string $to, string $message): bool
    {
        echo "EMAIL to $to: $message\n";
        return true;
    }
}

final class FakeNotifier implements Notifier
{
    /** @var list<string> */
    public array $sent = [];

    public function send(string $to, string $message): bool
    {
        $this->sent[] = "$to|$message";
        return true;
    }
}

final class OrderService
{
    public function __construct(private Notifier $notifier) {}

    public function place(string $customer, float $total): void
    {
        // ... save the order ...
        $this->notifier->send($customer, sprintf('Order of %.2f received', $total));
    }
}

(new OrderService(new EmailNotifier()))->place('asha@example.com', 49.9);

$fake = new FakeNotifier();
(new OrderService($fake))->place('test@example.com', 10);
echo count($fake->sent), ' message recorded: ', $fake->sent[0], "\n";
