<?php
declare(strict_types=1);

const MAX_ATTEMPTS = 3;
const WINDOW = 60;

function may_try(array &$session, int $now): bool
{
    $attempts = array_filter($session['fails'] ?? [], fn (int $t) => $now - $t < WINDOW);
    $session['fails'] = array_values($attempts);
    return count($attempts) < MAX_ATTEMPTS;
}

function record_failure(array &$session, int $now): void
{
    $session['fails'][] = $now;
}

$s = [];
foreach ([0, 10, 20, 30, 70, 85] as $t) {
    $allowed = may_try($s, $t);
    echo "t=$t ", $allowed ? 'allowed' : 'blocked', "\n";
    if ($allowed) { record_failure($s, $t); }
}
