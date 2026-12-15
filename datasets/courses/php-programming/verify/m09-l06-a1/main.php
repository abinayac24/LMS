<?php
declare(strict_types=1);

/** @return Generator<int, array{line:int, row:array<string,string>}> */
function rows(string $path): Generator
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    $line = 1;
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        $line++;
        yield ['line' => $line, 'row' => count($row) === count($header) ? array_combine($header, $row) : []];
    }
    fclose($h);
}

function problem(array $r): ?string
{
    if ($r === []) { return 'wrong number of columns'; }
    $d = DateTimeImmutable::createFromFormat('Y-m-d', $r['date']);
    if ($d === false || $d->format('Y-m-d') !== $r['date']) { return 'invalid date'; }
    if (trim($r['product']) === '') { return 'missing product'; }
    if (filter_var($r['quantity'], FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 1000]]) === false) { return 'invalid quantity'; }
    if (!is_numeric($r['unit_price']) || (float) $r['unit_price'] <= 0) { return 'invalid price'; }
    return null;
}

$path = tempnam(sys_get_temp_dir(), 'sales');
file_put_contents($path, implode("\n", [
    'date,product,quantity,unit_price',
    '2026-05-01,Pen,10,1.50',
    '2026-05-01,Book,2,12.00',
    '2026-05-02,Pen,5,1.50',
    '2026-02-30,Pen,1,1.50',
    '2026-05-02,Lamp,0,25.00',
    '2026-05-03,Book,3,12.00',
    '2026-05-03,,1,5.00',
    '2026-05-03,Lamp,1,abc',
    'broken,row',
]) . "\n");

$count = 0; $revenue = 0.0; $byProduct = []; $byDay = []; $rejects = [];
foreach (rows($path) as ['line' => $line, 'row' => $r]) {
    if (($why = problem($r)) !== null) { $rejects[] = [$line, $why]; continue; }
    $amount = (int) $r['quantity'] * (float) $r['unit_price'];
    $count++;
    $revenue += $amount;
    $byProduct[$r['product']] = ($byProduct[$r['product']] ?? 0) + $amount;
    $byDay[$r['date']] = ($byDay[$r['date']] ?? 0) + $amount;
}
arsort($byProduct);
arsort($byDay);

$summary = [
    'validRows' => $count,
    'revenue' => round($revenue, 2),
    'byProduct' => array_map(fn ($v) => round($v, 2), $byProduct),
    'bestDay' => ['date' => array_key_first($byDay), 'revenue' => round(reset($byDay), 2)],
];
echo json_encode($summary, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION), "\n";
foreach ($rejects as [$line, $why]) { echo "rejected line $line: $why\n"; }
unlink($path);
