<?php
declare(strict_types=1);

final class Connection
{
    public array $log = [];
    public function begin(): void { $this->log[] = 'begin'; }
    public function commit(): void { $this->log[] = 'commit'; }
    public function rollback(): void { $this->log[] = 'rollback'; }
    public function release(): void { $this->log[] = 'release'; }
}

function transaction(Connection $c, callable $work): mixed
{
    $c->begin();
    try {
        $result = $work();
        $c->commit();
        return $result;
    } catch (Throwable $e) {
        $c->rollback();
        throw $e;
    } finally {
        $c->release();
    }
}

$c = new Connection();
echo transaction($c, fn () => 'saved'), ' -> ', implode(',', $c->log), "\n";

$c2 = new Connection();
try {
    transaction($c2, fn () => throw new RuntimeException('constraint violated'));
} catch (RuntimeException $e) {
    echo $e->getMessage(), ' -> ', implode(',', $c2->log), "\n";
}
