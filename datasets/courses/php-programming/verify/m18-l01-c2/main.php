<?php
declare(strict_types=1);

$invoices = [
    1 => ['id' => 1, 'owner' => 10, 'total' => 120],
    2 => ['id' => 2, 'owner' => 11, 'total' => 999],
];

function show_vulnerable(array $invoices, array $user, int $id): ?array
{
    return $invoices[$id] ?? null;                     // any logged-in user can read any id
}

function show_safe(array $invoices, array $user, int $id): ?array
{
    $inv = $invoices[$id] ?? null;
    if ($inv === null || ($inv['owner'] !== $user['id'] && $user['role'] !== 'admin')) {
        return null;                                    // same answer for "missing" and "not yours"
    }
    return $inv;
}

$user = ['id' => 10, 'role' => 'customer'];
echo 'vulnerable, own invoice: ', json_encode(show_vulnerable($invoices, $user, 1)), "\n";
echo 'vulnerable, invoice 2: ', json_encode(show_vulnerable($invoices, $user, 2)), "\n";
echo 'safe, invoice 2: ', json_encode(show_safe($invoices, $user, 2)), "\n";
echo 'safe, missing invoice: ', json_encode(show_safe($invoices, $user, 77)), "\n";
echo 'safe, admin reads 2: ', json_encode(show_safe($invoices, ['id' => 1, 'role' => 'admin'], 2)), "\n";
