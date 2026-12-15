<?php
declare(strict_types=1);

function parseLogLine(string $line): ?array
{
    $pattern = '/^(?<date>\d{4}-\d{2}-\d{2}) (?<time>\d{2}:\d{2}:\d{2}) \[(?<level>[A-Z]+)\] (?<message>.+)$/';
    if (preg_match($pattern, $line, $m) !== 1) {
        return null;
    }
    return ["date" => $m['date'], "time" => $m['time'], "level" => $m['level'], "message" => $m['message']];
}

$lines = [
    "2026-12-14 09:15:02 [ERROR] Disk full on /dev/sda1",
    "2026-12-14 09:16:10 [INFO] Backup started",
    "garbage line",
    "2026-12-14 09:20:45 [ERROR] Backup failed",
    "2026-12-14 09:21:00 [WARN] Retrying in 60 seconds",
];

$perLevel = [];
foreach ($lines as $line) {
    $entry = parseLogLine($line);
    if ($entry === null) {
        echo "Skipped: $line\n";
        continue;
    }
    $perLevel[$entry['level']] = ($perLevel[$entry['level']] ?? 0) + 1;
}
ksort($perLevel);
foreach ($perLevel as $level => $n) {
    printf("%-6s %d\n", $level, $n);
}
$first = parseLogLine($lines[0]);
echo "First message: {$first['message']} at {$first['time']}\n";
