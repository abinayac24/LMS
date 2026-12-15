<?php
declare(strict_types=1);

final class LibraryApi
{
    private array $books = [
        1 => ['id' => 1, 'title' => 'Learning PHP', 'year' => 2021],
        2 => ['id' => 2, 'title' => 'PHP Security', 'year' => 2019],
        3 => ['id' => 3, 'title' => 'Web APIs', 'year' => 2023],
    ];
    private int $next = 4;
    private array $reservations = [];

    /** @param array<string, array{user:string, role:string}> $tokens */
    public function __construct(private array $tokens) {}

    /** @return array{int, array, array} status, headers, data */
    public function handle(string $method, string $path, array $query = [], array $headers = [], string $body = ''): array
    {
        $path = rtrim($path, '/');
        if ($path === '/books') {
            return match ($method) {
                'GET' => $this->list($query),
                'POST' => $this->create($headers, $body),
                default => $this->error(405, 'method_not_allowed', 'Use GET or POST', ['Allow' => 'GET, POST']),
            };
        }
        if (preg_match('#^/books/(\d+)$#', $path, $m) === 1) {
            return $method === 'DELETE' ? $this->delete($headers, (int) $m[1])
                : $this->error(405, 'method_not_allowed', 'Use DELETE', ['Allow' => 'DELETE']);
        }
        if (preg_match('#^/books/(\d+)/reservations$#', $path, $m) === 1) {
            return $method === 'POST' ? $this->reserve($headers, (int) $m[1])
                : $this->error(405, 'method_not_allowed', 'Use POST', ['Allow' => 'POST']);
        }
        return $this->error(404, 'not_found', 'No such route');
    }

    private function error(int $status, string $code, string $message, array $headers = []): array
    {
        return [$status, $headers, ['error' => ['code' => $code, 'message' => $message]]];
    }

    private function auth(array $headers): ?array
    {
        $h = $headers['Authorization'] ?? '';
        return str_starts_with($h, 'Bearer ') ? ($this->tokens[substr($h, 7)] ?? null) : null;
    }

    private function list(array $query): array
    {
        $items = array_values($this->books);
        if (($q = trim((string) ($query['q'] ?? ''))) !== '') {
            $items = array_values(array_filter($items, fn ($b) => stripos($b['title'], $q) !== false));
        }
        $sort = in_array($query['sort'] ?? '', ['title', 'year'], true) ? $query['sort'] : 'title';
        usort($items, fn ($a, $b) => $a[$sort] <=> $b[$sort]);
        $per = min(max((int) ($query['per_page'] ?? 10), 1), 20);
        $page = max((int) ($query['page'] ?? 1), 1);
        return [200, [], ['data' => array_slice($items, ($page - 1) * $per, $per), 'meta' => ['total' => count($items), 'page' => $page, 'per_page' => $per]]];
    }

    private function create(array $headers, string $body): array
    {
        $user = $this->auth($headers);
        if ($user === null) { return $this->error(401, 'unauthenticated', 'Bearer token required', ['WWW-Authenticate' => 'Bearer']); }
        if ($user['role'] !== 'librarian') { return $this->error(403, 'forbidden', 'Librarian role required'); }
        $doc = json_decode($body, true);
        if (!is_array($doc)) { return $this->error(400, 'invalid_json', 'Body is not valid JSON'); }
        $year = filter_var($doc['year'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1400, 'max_range' => 2100]]);
        if (trim((string) ($doc['title'] ?? '')) === '' || $year === false) {
            return $this->error(422, 'validation_failed', 'title is required and year must be 1400-2100');
        }
        $book = ['id' => $this->next++, 'title' => trim($doc['title']), 'year' => $year];
        $this->books[$book['id']] = $book;
        return [201, ['Location' => '/books/' . $book['id']], ['data' => $book]];
    }

    private function delete(array $headers, int $id): array
    {
        $user = $this->auth($headers);
        if ($user === null) { return $this->error(401, 'unauthenticated', 'Bearer token required', ['WWW-Authenticate' => 'Bearer']); }
        if ($user['role'] !== 'librarian') { return $this->error(403, 'forbidden', 'Librarian role required'); }
        if (!isset($this->books[$id])) { return $this->error(404, 'not_found', "Book $id not found"); }
        unset($this->books[$id]);
        return [204, [], []];
    }

    private function reserve(array $headers, int $id): array
    {
        $user = $this->auth($headers);
        if ($user === null) { return $this->error(401, 'unauthenticated', 'Bearer token required', ['WWW-Authenticate' => 'Bearer']); }
        if (!isset($this->books[$id])) { return $this->error(404, 'not_found', "Book $id not found"); }
        $key = $user['user'] . ':' . $id;
        if (isset($this->reservations[$key])) { return $this->error(409, 'already_reserved', 'You already reserved this book'); }
        $this->reservations[$key] = true;
        return [201, [], ['data' => ['book' => $id, 'member' => $user['user']]]];
    }
}

$api = new LibraryApi(['lib-token' => ['user' => 'mr.rao', 'role' => 'librarian'], 'member-token' => ['user' => 'asha', 'role' => 'member']]);
$lib = ['Authorization' => 'Bearer lib-token'];
$mem = ['Authorization' => 'Bearer member-token'];
$calls = [
    ['GET', '/books', ['q' => 'php', 'sort' => 'year'], [], ''],
    ['GET', '/books', ['per_page' => '2', 'page' => '2'], [], ''],
    ['POST', '/books', [], [], '{}'],
    ['POST', '/books', [], $mem, '{"title":"X","year":2000}'],
    ['POST', '/books', [], $lib, '{oops'],
    ['POST', '/books', [], $lib, '{"title":"Clean Code","year":3000}'],
    ['POST', '/books', [], $lib, '{"title":"Clean Code","year":2008}'],
    ['POST', '/books/1/reservations', [], $mem, ''],
    ['POST', '/books/1/reservations', [], $mem, ''],
    ['POST', '/books/99/reservations', [], $mem, ''],
    ['DELETE', '/books/2', [], $mem, ''],
    ['DELETE', '/books/2', [], $lib, ''],
    ['DELETE', '/books/2', [], $lib, ''],
    ['PUT', '/books', [], [], ''],
    ['GET', '/shelves', [], [], ''],
];
foreach ($calls as [$m, $p, $q, $h, $b]) {
    [$status, $hd, $data] = $api->handle($m, $p, $q, $h, $b);
    echo str_pad("$m $p", 28), $status, $hd === [] ? '' : ' ' . json_encode($hd), ' ', $data === [] ? '(no body)' : json_encode($data), "\n";
}
