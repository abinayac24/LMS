<?php
declare(strict_types=1);

function handle_post(array &$session, array $post): string
{
    if (!isset($session['csrf'], $post['csrf']) || !hash_equals($session['csrf'], (string) $post['csrf'])) {
        return '403 Forbidden: invalid CSRF token';
    }
    $name = trim((string) ($post['name'] ?? ''));
    if ($name === '') {
        $session['flash'][] = ['type' => 'error', 'message' => 'Name is required.'];
        return 'redirect: /profile (form again)';
    }
    $session['flash'][] = ['type' => 'success', 'message' => "Saved $name."];
    return 'redirect: /profile';
}

$session = ['csrf' => 'token-123'];
echo handle_post($session, ['name' => 'Ravi']), "\n";
echo handle_post($session, ['name' => '', 'csrf' => 'token-123']), "\n";
echo handle_post($session, ['name' => 'Ravi', 'csrf' => 'token-123']), "\n";
echo json_encode($session['flash']), "\n";
