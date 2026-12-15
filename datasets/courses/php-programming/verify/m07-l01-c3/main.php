<?php
declare(strict_types=1);

function route(string $method, array $post): string
{
    if ($method === 'POST') {
        // ... validate and save, then redirect so a refresh does not resubmit
        return 'header("Location: /thanks.php"); exit;  (after saving ' . count($post) . ' fields)';
    }
    return 'render the empty form';
}

echo route('GET', []), "\n";
echo route('POST', ['a' => '1', 'b' => '2']), "\n";
