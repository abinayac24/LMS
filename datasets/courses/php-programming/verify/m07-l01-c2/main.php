<?php
declare(strict_types=1);

/** @param array<string,mixed> $post */
function handle_contact(array $post): string
{
    $name = trim((string) ($post['name'] ?? ''));
    $message = trim((string) ($post['message'] ?? ''));
    if ($name === '' || $message === '') {
        return 'Please fill in every field.';
    }
    return 'Thank you, ' . $name . '. We received ' . strlen($message) . ' characters.';
}

echo handle_contact([]), "\n";
echo handle_contact(['name' => '  Ravi ', 'message' => 'Hello there']), "\n";
