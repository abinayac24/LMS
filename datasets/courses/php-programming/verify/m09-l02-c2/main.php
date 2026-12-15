<?php
declare(strict_types=1);

/** @return Generator<int, array<string,string>> */
function read_records(string $path): Generator
{
    $h = fopen($path, 'r');
    if ($h === false) { throw new RuntimeException("Cannot open $path"); }
    try {
        $header = fgetcsv($h, 0, ',', '"', '');
        while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
            if ($row === [null] || count($row) !== count($header)) { continue; }   // skip blank or malformed rows
            yield array_combine($header, $row);
        }
    } finally {
        fclose($h);
    }
}

$path = tempnam(sys_get_temp_dir(), 'orders');
file_put_contents($path, "sku,qty,price\nPEN,10,1.50\n\nBROKEN,2\nBOOK,2,12.00\n");

$total = 0.0;
foreach (read_records($path) as $i => $r) {
    $line = (int) $r['qty'] * (float) $r['price'];
    $total += $line;
    printf("%s x%d = %.2f\n", $r['sku'], $r['qty'], $line);
}
printf("total %.2f\n", $total);
unlink($path);
