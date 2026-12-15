<?php
declare(strict_types=1);

function csv_cell(string $value): string
{
    return preg_match('/^[=+\-@\t\r]/', $value) === 1 ? "'" . $value : $value;
}

$rows = [['name', 'comment'], ['Meera', 'Great!'], ['=HYPERLINK("http://evil.example","click")', '+1 555 0100'], ['@SUM(A1:A9)', 'note']];
$out = fopen('php://output', 'w');
foreach ($rows as $row) {
    fputcsv($out, array_map('csv_cell', $row), ',', '"', '');
}
fclose($out);
