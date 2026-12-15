<?php
declare(strict_types=1);

final class ImportFailed extends RuntimeException
{
    /** @param array<int,string> $rowErrors */
    public function __construct(public readonly array $rowErrors, public readonly int $imported)
    {
        parent::__construct(sprintf('%d row(s) failed, %d imported', count($rowErrors), $imported));
    }
}

function import_row(array $row): array
{
    if (($row['sku'] ?? '') === '') { throw new InvalidArgumentException('missing SKU'); }
    if (!is_numeric($row['qty'] ?? null) || (int) $row['qty'] < 0) { throw new InvalidArgumentException('bad quantity'); }
    return ['sku' => $row['sku'], 'qty' => (int) $row['qty']];
}

function import_all(array $rows): array
{
    $done = [];
    $errors = [];
    foreach ($rows as $i => $row) {
        try {
            $done[] = import_row($row);
        } catch (InvalidArgumentException $e) {
            $errors[$i + 1] = $e->getMessage();
        }
    }
    if ($errors !== []) {
        throw new ImportFailed($errors, count($done));
    }
    return $done;
}

$rows = [['sku' => 'A1', 'qty' => '5'], ['sku' => '', 'qty' => '1'], ['sku' => 'B2', 'qty' => 'x'], ['sku' => 'C3', 'qty' => '0']];
try {
    import_all($rows);
} catch (ImportFailed $e) {
    echo $e->getMessage(), "\n";
    foreach ($e->rowErrors as $row => $why) { echo "  row $row: $why\n"; }
}
echo count(import_all([['sku' => 'Z9', 'qty' => '2']])), " row imported cleanly\n";
