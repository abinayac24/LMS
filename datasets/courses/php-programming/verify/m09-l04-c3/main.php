<?php
declare(strict_types=1);

function read_rows(string $path): Generator
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        if (count($row) === count($header)) { yield array_combine($header, $row); }
    }
    fclose($h);
}

$p = tempnam(sys_get_temp_dir(), 'ord');
file_put_contents($p, "customer,item,amount\nAsha,Pen,3.50\nRavi,Book,12.00\nAsha,Book,12.00\nMeera,Pen,1.75\nRavi,Pen,3.50\n");

$report = [];
foreach (read_rows($p) as $r) {
    $report[$r['customer']]['orders'] = ($report[$r['customer']]['orders'] ?? 0) + 1;
    $report[$r['customer']]['total'] = round(($report[$r['customer']]['total'] ?? 0) + (float) $r['amount'], 2);
}
ksort($report);
echo json_encode($report, JSON_PRETTY_PRINT | JSON_PRESERVE_ZERO_FRACTION), "\n";
unlink($p);
