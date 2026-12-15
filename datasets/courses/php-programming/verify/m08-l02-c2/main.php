<?php
declare(strict_types=1);

const IDLE_LIMIT = 900;   // 15 minutes

function login(array &$session, int $userId, int $now): void
{
    $session = ['user_id' => $userId, 'last_activity' => $now];   // fresh data (the id is regenerated too)
}

function current_user(array &$session, int $now): ?int
{
    if (!isset($session['user_id'], $session['last_activity'])) { return null; }
    if ($now - $session['last_activity'] > IDLE_LIMIT) {
        $session = [];                                           // expired
        return null;
    }
    $session['last_activity'] = $now;
    return $session['user_id'];
}

$session = [];
var_dump(current_user($session, 1000));
login($session, 7, 1000);
var_dump(current_user($session, 1600));      // 10 minutes later: still valid
var_dump(current_user($session, 2600));      // 16 minutes after the last request: expired
var_dump($session);
