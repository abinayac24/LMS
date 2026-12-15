<?php
declare(strict_types=1);

abstract class Report
{
    final public function render(array $rows): string
    {
        $out = $this->header() . "\n";
        foreach ($rows as $row) {
            $out .= $this->line($row) . "\n";
        }
        return $out . $this->footer(count($rows));
    }

    abstract protected function header(): string;
    abstract protected function line(array $row): string;

    protected function footer(int $n): string { return "($n rows)"; }
}

final class CsvReport extends Report
{
    protected function header(): string { return 'name,score'; }
    protected function line(array $row): string { return $row['name'] . ',' . $row['score']; }
}

final class TextReport extends Report
{
    protected function header(): string { return strtoupper('scores'); }
    protected function line(array $row): string { return sprintf('%-6s %3d', $row['name'], $row['score']); }
    protected function footer(int $n): string { return "total: $n"; }
}

$rows = [['name' => 'Asha', 'score' => 91], ['name' => 'Ravi', 'score' => 78]];
echo (new CsvReport())->render($rows), "\n\n", (new TextReport())->render($rows), "\n";
