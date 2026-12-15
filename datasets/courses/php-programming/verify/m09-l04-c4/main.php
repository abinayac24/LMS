<?php
declare(strict_types=1);

$in = tempnam(sys_get_temp_dir(), 'in');
file_put_contents($in, "sku,name,price\nA1,Pen,1.50\n,Marker,2.00\nB2,Book,abc\nC3,Tape,0.99\n");

$good = [];
$rejectsPath = tempnam(sys_get_temp_dir(), 'rej');
$rej = fopen($rejectsPath, 'w');
fputcsv($rej, ['line', 'reason'], ',', '"', '');

$h = fopen($in, 'r');
$header = fgetcsv($h, 0, ',', '"', '');
$line = 1;
while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
    $line++;
    $r = array_combine($header, $row);
    if ($r['sku'] === '') {
        fputcsv($rej, [$line, 'empty SKU'], ',', '"', '');
    } elseif (!is_numeric($r['price'])) {
        fputcsv($rej, [$line, 'price is not a number'], ',', '"', '');
    } else {
        $good[] = ['sku' => $r['sku'], 'name' => $r['name'], 'price' => (float) $r['price']];
    }
}
fclose($h);
fclose($rej);

echo json_encode($good), "\n";
echo file_get_contents($rejectsPath);
printf("%d accepted, %d rejected\n", count($good), count(file($rejectsPath)) - 1);
unlink($in);
unlink($rejectsPath);
