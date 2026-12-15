<?php
declare(strict_types=1);

$password = 'correct horse battery';
$hash = password_hash($password, PASSWORD_DEFAULT);

echo 'Prefix: ' . substr($hash, 0, 4) . PHP_EOL;
echo 'Length: ' . strlen($hash) . PHP_EOL;
echo 'Right password: ' . var_export(password_verify($password, $hash), true) . PHP_EOL;
echo 'Wrong password: ' . var_export(password_verify('Correct horse battery', $hash), true) . PHP_EOL;

$second = password_hash($password, PASSWORD_DEFAULT);
echo 'Same hash twice: ' . var_export($hash === $second, true) . PHP_EOL;
echo 'Second also verifies: ' . var_export(password_verify($password, $second), true) . PHP_EOL;

$info = password_get_info($hash);
echo 'Algorithm: ' . $info['algoName'] . PHP_EOL;
echo 'Cost: ' . $info['options']['cost'] . PHP_EOL;
echo 'Needs rehash at cost 12: '
    . var_export(password_needs_rehash($hash, PASSWORD_DEFAULT, ['cost' => 12]), true) . PHP_EOL;
