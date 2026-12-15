<?php
declare(strict_types=1);

function flash(array &$session, string $type, string $message): void
{
    $session['flash'][] = ['type' => $type, 'message' => $message];
}

function take_flashes(array &$session): array
{
    $messages = $session['flash'] ?? [];
    unset($session['flash']);
    return $messages;
}

$session = [];
flash($session, 'success', 'Profile saved.');
flash($session, 'warning', 'Your password expires in 5 days.');

foreach (take_flashes($session) as $f) {
    echo '[', $f['type'], '] ', htmlspecialchars($f['message'], ENT_QUOTES, 'UTF-8'), "\n";
}
echo 'after reading: ', count(take_flashes($session)), " messages\n";
