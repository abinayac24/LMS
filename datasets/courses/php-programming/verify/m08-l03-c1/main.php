<?php
declare(strict_types=1);

function csrf_token(array &$session): string
{
    if (empty($session['csrf'])) {
        $session['csrf'] = bin2hex(random_bytes(32));
    }
    return $session['csrf'];
}

function csrf_field(array &$session): string
{
    return '<input type="hidden" name="csrf" value="' . htmlspecialchars(csrf_token($session), ENT_QUOTES, 'UTF-8') . '">';
}

function csrf_valid(array $session, ?string $submitted): bool
{
    return isset($session['csrf'], $submitted) && hash_equals($session['csrf'], $submitted);
}

$session = [];
$field = csrf_field($session);
echo strlen($session['csrf']), " hex characters\n";
echo str_starts_with($field, '<input type="hidden" name="csrf" value="') ? "field ok\n" : "field wrong\n";
var_dump(csrf_valid($session, $session['csrf']));
var_dump(csrf_valid($session, 'forged-token'));
var_dump(csrf_valid($session, null));
var_dump(csrf_valid([], 'anything'));
