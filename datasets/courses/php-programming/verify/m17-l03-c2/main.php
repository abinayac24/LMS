<?php
declare(strict_types=1);

final class Counter
{
    public int $passed = 0;
    public int $failed = 0;
}

function test(Counter $c, string $name, callable $fn): void
{
    try {
        $fn();
        $c->passed++;
        echo "PASS $name\n";
    } catch (Throwable $e) {
        $c->failed++;
        echo "FAIL $name: ", $e->getMessage(), "\n";
    }
}

function assert_same(mixed $expected, mixed $actual): void
{
    if ($expected !== $actual) {
        throw new RuntimeException('expected ' . var_export($expected, true) . ', got ' . var_export($actual, true));
    }
}

function assert_throws(string $class, callable $fn): void
{
    try {
        $fn();
    } catch (Throwable $e) {
        if (!$e instanceof $class) {
            throw new RuntimeException("expected $class, got " . $e::class);
        }
        return;
    }
    throw new RuntimeException("expected $class, nothing thrown");
}

function can_transition(string $from, string $to): bool
{
    $flow = ['open' => ['in_progress', 'closed'], 'in_progress' => ['resolved', 'open'], 'resolved' => ['closed', 'in_progress'], 'closed' => []];
    if (!isset($flow[$from])) {
        throw new InvalidArgumentException("Unknown status $from");
    }
    return in_array($to, $flow[$from], true);
}

$c = new Counter();
test($c, 'open can start work', fn () => assert_same(true, can_transition('open', 'in_progress')));
test($c, 'open cannot jump to resolved', fn () => assert_same(false, can_transition('open', 'resolved')));
test($c, 'closed is final', fn () => assert_same(false, can_transition('closed', 'open')));
test($c, 'unknown status is rejected', fn () => assert_throws(InvalidArgumentException::class, fn () => can_transition('deleted', 'open')));
test($c, 'this test is wrong on purpose', fn () => assert_same(true, can_transition('closed', 'open')));
echo "passed: {$c->passed}, failed: {$c->failed}\n";
