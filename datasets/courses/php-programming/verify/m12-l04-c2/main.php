<?php
declare(strict_types=1);

final class ValidationException extends InvalidArgumentException
{
    /** @param array<string,string> $errors */
    public function __construct(private array $errors)
    {
        parent::__construct('Validation failed for: ' . implode(', ', array_keys($errors)));
    }
    public function errors(): array { return $this->errors; }
}

function check_signup(array $in): void
{
    $errors = [];
    if (strlen((string) ($in['name'] ?? '')) < 2) { $errors['name'] = 'too short'; }
    if (!filter_var($in['email'] ?? '', FILTER_VALIDATE_EMAIL)) { $errors['email'] = 'invalid'; }
    if ($errors !== []) { throw new ValidationException($errors); }
}

function retry(callable $fn, int $times): mixed
{
    $last = null;
    for ($attempt = 1; $attempt <= $times; $attempt++) {
        try {
            return $fn($attempt);
        } catch (Throwable $e) {
            $last = $e;
            echo "attempt $attempt failed: {$e->getMessage()}\n";
        }
    }
    throw $last;
}

try {
    check_signup(['name' => 'A', 'email' => 'nope']);
} catch (ValidationException $e) {
    echo $e->getMessage(), ' ', json_encode($e->errors()), "\n";
}

echo retry(fn (int $n) => $n < 3 ? throw new RuntimeException('not yet') : "success on $n", 5), "\n";
try {
    retry(fn () => throw new RuntimeException('always fails'), 2);
} catch (RuntimeException $e) {
    echo 'gave up: ', $e->getMessage(), "\n";
}
