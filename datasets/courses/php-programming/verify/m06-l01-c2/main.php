<?php
declare(strict_types=1);

$order = ["id" => 1042, "customer" => "Ravi", "total" => 89.9];

$email = <<<MAIL
    Dear {$order['customer']},
    your order #{$order['id']} has been received.
    Amount due: {$order['total']} EUR
    MAIL;

$raw = <<<'TXT'
    Variables like $order stay as written here.
    Even \n is not an escape.
    TXT;

echo $email, "\n";
echo "---\n";
echo $raw, "\n";
