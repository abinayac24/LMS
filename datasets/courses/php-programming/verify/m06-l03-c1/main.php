<?php
declare(strict_types=1);

$codes = ["PHP-101", "php-101", "JAVA-2", "SQL-310"];
foreach ($codes as $code) {
    $ok = preg_match('/^[A-Z]{3,4}-\d{3}$/', $code);
    echo str_pad($code, 8) . ($ok === 1 ? "valid" : "invalid") . "\n";
}

$date = "Invoice date: 2026-12-14";
if (preg_match('/(?<year>\d{4})-(?<month>\d{2})-(?<day>\d{2})/', $date, $m)) {
    echo "Full match: {$m[0]}\n";
    echo "Day {$m['day']}, month {$m['month']}, year {$m['year']}\n";
}
