<?php
declare(strict_types=1);

function clampInt(int $val, int $min, int $max): int
{
    return max($min, min($max, $val));
}

function makeMultiplier(float $factor): Closure
{
    return fn(int|float $n): float => $n * $factor;
}

function retryOp(callable $op, int $maxAttempts): mixed
{
    for ($attempt = 1; $attempt <= $maxAttempts; $attempt++) {
        try {
            return $op($attempt);
        } catch (RuntimeException $e) {
            if ($attempt === $maxAttempts) {
                throw $e;
            }
        }
    }
    return null;
}

function sumNested(array $items): int
{
    $total = 0;
    foreach ($items as $item) {
        $total += is_array($item) ? sumNested($item) : (int) $item;
    }
    return $total;
}

echo "Clamp: " . clampInt(-5, 0, 10) . ", " . clampInt(7, 0, 10) . ", " . clampInt(99, 0, 10) . "\n";
$double = makeMultiplier(2.5);
echo "2.5 x 4 = " . $double(4) . "\n";

$res = retryOp(function (int $try): string {
    if ($try < 3) {
        throw new RuntimeException("Temporary hiccup #$try");
    }
    return "Connected on try #$try";
}, 4);
echo $res . "\n";
echo "Nested sum: " . sumNested([1, [2, [3, 4]], 5]) . "\n";
