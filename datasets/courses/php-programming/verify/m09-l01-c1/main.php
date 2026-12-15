<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'php101');
$written = file_put_contents($path, "first line\nsecond line\n", LOCK_EX);
file_put_contents($path, "third line\n", FILE_APPEND | LOCK_EX);

echo "bytes written first: $written\n";
echo 'size now: ', filesize($path), " bytes\n";
echo file_get_contents($path);

$lines = file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
echo count($lines), ' lines; last = ', end($lines), "\n";

var_dump(@file_get_contents($path . '.missing'));
unlink($path);
var_dump(file_exists($path));
