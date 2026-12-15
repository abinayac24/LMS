<?php
declare(strict_types=1);

class AppException extends RuntimeException
{
    public function userMessage(): string { return 'Something went wrong. Please try again later.'; }
}
final class NotFound extends AppException
{
    public function userMessage(): string { return 'We could not find what you asked for.'; }
}
final class Forbidden extends AppException
{
    public function userMessage(): string { return 'You do not have access to this page.'; }
}

function controller(string $case, array &$log): string
{
    try {
        match ($case) {
            'missing' => throw new NotFound('Product 99 not found in table products'),
            'denied' => throw new Forbidden('User 5 lacks role admin'),
            'db' => throw new AppException('SQLSTATE[HY000]: connection refused to 10.0.0.5'),
            'bug' => throw new TypeError('internal bug'),
            default => null,
        };
        return '200 OK';
    } catch (AppException $e) {
        $log[] = '[app] ' . $e->getMessage();            // full detail for the log
        return ($e instanceof NotFound ? '404 ' : ($e instanceof Forbidden ? '403 ' : '500 ')) . $e->userMessage();
    } catch (Throwable $e) {
        $log[] = '[bug] ' . get_class($e) . ': ' . $e->getMessage();
        return '500 Something went wrong. Please try again later.';
    }
}

$log = [];
foreach (['ok', 'missing', 'denied', 'db', 'bug'] as $case) {
    echo str_pad($case, 8) . controller($case, $log) . "\n";
}
echo "--- log (never shown to users) ---\n", implode("\n", $log), "\n";
