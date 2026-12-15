<?php
declare(strict_types=1);

function safe_path(string $baseDir, string $userFile): ?string
{
    $base = realpath($baseDir);
    $full = realpath($baseDir . DIRECTORY_SEPARATOR . $userFile);
    if ($base === false || $full === false) { return null; }
    return str_starts_with($full, $base . DIRECTORY_SEPARATOR) ? $full : null;
}

$base = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'safe_demo';
mkdir($base, 0775, true);
file_put_contents($base . '/report.txt', 'ok');

var_dump(safe_path($base, 'report.txt') !== null);
var_dump(safe_path($base, '../' . basename($base) . '/report.txt') !== null);   // resolves back inside
var_dump(safe_path($base, '../../../etc/passwd'));
var_dump(safe_path($base, 'missing.txt'));

unlink($base . '/report.txt');
rmdir($base);
