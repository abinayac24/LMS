<?php
declare(strict_types=1);

session_set_cookie_params([
    'lifetime' => 0,
    'path' => '/',
    'secure' => true,
    'httponly' => true,
    'samesite' => 'Lax',
]);
$p = session_get_cookie_params();
echo 'secure=', var_export($p['secure'], true), ' httponly=', var_export($p['httponly'], true), ' samesite=', $p['samesite'], "\n";
echo 'use_only_cookies=', ini_get('session.use_only_cookies'), "\n";
