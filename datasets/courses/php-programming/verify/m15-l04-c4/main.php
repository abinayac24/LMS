<?php
declare(strict_types=1);

final class TaskApi
{
    private array $tasks = [];
    private int $next = 1;

    public function handle(string $method, string $path, array $query = [], string $body = ''): array
    {
        if ($path === '/tasks' && $method === 'GET') {
            $list = array_values($this->tasks);
            if (isset($query['done'])) {
                $want = filter_var($query['done'], FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE);
                if ($want === null) { return [400, ['error' => 'done must be true or false']]; }
                $list = array_values(array_filter($list, fn ($t) => $t['done'] === $want));
            }
            return [200, $list];
        }
        if ($path === '/tasks' && $method === 'POST') {
            $doc = json_decode($body, true);
            if (!is_array($doc) || trim((string) ($doc['title'] ?? '')) === '') { return [422, ['error' => 'title is required']]; }
            $t = ['id' => $this->next++, 'title' => trim($doc['title']), 'done' => false];
            $this->tasks[$t['id']] = $t;
            return [201, $t];
        }
        if (preg_match('#^/tasks/(\d+)$#', $path, $m) === 1) {
            $id = (int) $m[1];
            if (!isset($this->tasks[$id])) { return [404, ['error' => 'Task not found']]; }
            if ($method === 'PATCH') {
                $doc = json_decode($body, true);
                if (!is_array($doc)) { return [400, ['error' => 'invalid JSON']]; }
                if (isset($doc['title'])) { $this->tasks[$id]['title'] = trim((string) $doc['title']); }
                if (isset($doc['done']) && is_bool($doc['done'])) { $this->tasks[$id]['done'] = $doc['done']; }
                return [200, $this->tasks[$id]];
            }
            if ($method === 'DELETE') { unset($this->tasks[$id]); return [204, []]; }
        }
        return [404, ['error' => 'Not found']];
    }
}

$api = new TaskApi();
foreach ([
    ['POST', '/tasks', [], '{"title":"Write module"}'],
    ['POST', '/tasks', [], '{"title":"Review quiz"}'],
    ['POST', '/tasks', [], '{}'],
    ['PATCH', '/tasks/1', [], '{"done":true}'],
    ['GET', '/tasks', ['done' => 'true'], ''],
    ['GET', '/tasks', ['done' => 'maybe'], ''],
    ['DELETE', '/tasks/2', [], ''],
    ['PATCH', '/tasks/2', [], '{"done":true}'],
    ['GET', '/tasks', [], ''],
] as [$m, $p, $q, $b]) {
    [$s, $out] = $api->handle($m, $p, $q, $b);
    echo str_pad("$m $p", 16), $s, ' ', $out === [] ? '(no body)' : json_encode($out), "\n";
}
