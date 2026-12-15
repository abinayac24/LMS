<?php
declare(strict_types=1);

$seconds = 100000;
$days = intdiv($seconds, 86400);
$rest = $seconds % 86400;
$hours = intdiv($rest, 3600);
$rest %= 3600;
$minutes = intdiv($rest, 60);
$secs = $rest % 60;

echo "$seconds seconds = $days day(s), $hours hour(s), $minutes minute(s), $secs second(s)\n";
