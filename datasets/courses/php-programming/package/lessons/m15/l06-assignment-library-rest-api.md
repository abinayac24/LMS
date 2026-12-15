## Learning objectives

- Design and implement a small, secure, well-behaved REST API that can be tested as a function.
- Apply authentication, validation, pagination and uniform errors in one deliverable.

## Context

A school library wants a JSON API for its catalogue so that a mobile app can search and reserve books. You will implement the API as a class whose `handle()` method takes the method, path, query, headers and body, and returns the status, the headers and the JSON data. Treat it as a real API: every error path must return the right status and a consistent error body.

## Assignment: Library REST API

Implement an in-memory REST API for books and reservations with token authentication.

### Requirements

1. `GET /books` (public) supports `q` (title search), `sort` (`title` or `year`, allow list), `page` and `per_page` (max 20) and returns `data` and `meta`.
2. `POST /books` requires a bearer token with the `librarian` role; validates `title` (required) and `year` (integer 1400-2100); returns 201 with a `Location` header.
3. `POST /books/{id}/reservations` requires any valid token, returns 201, 404 for an unknown book and 409 if the member already reserved the book.
4. `DELETE /books/{id}` requires the librarian role and returns 204; 403 for other roles, 401 without a token.
5. All errors use `{"error": {"code": ..., "message": ...}}`; invalid JSON is 400; wrong method on a known path is 405 with `Allow`.
6. Demonstrate at least twelve requests covering every status code above.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Routing, methods and status codes | 25 |
| Authentication and authorisation (401 vs 403) | 20 |
| Validation and uniform errors | 20 |
| Pagination, search and allow-listed sorting | 20 |
| Demonstration and code quality | 15 |

### Hints

- Keep the token table in the constructor: token => ['user' => ..., 'role' => ...].
- Check authentication first, then authorisation, then existence, then validation.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Library API reference solution

```php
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
```

Expected output:

```text
GET /books                  200 {"data":[{"id":2,"title":"PHP Security","year":2019},{"id":1,"title":"Learning PHP","year":2021}],"meta":{"total":2,"page":1,"per_page":10}}
GET /books                  200 {"data":[{"id":3,"title":"Web APIs","year":2023}],"meta":{"total":3,"page":2,"per_page":2}}
POST /books                 401 {"WWW-Authenticate":"Bearer"} {"error":{"code":"unauthenticated","message":"Bearer token required"}}
POST /books                 403 {"error":{"code":"forbidden","message":"Librarian role required"}}
POST /books                 400 {"error":{"code":"invalid_json","message":"Body is not valid JSON"}}
POST /books                 422 {"error":{"code":"validation_failed","message":"title is required and year must be 1400-2100"}}
POST /books                 201 {"Location":"\/books\/4"} {"data":{"id":4,"title":"Clean Code","year":2008}}
POST /books/1/reservations  201 {"data":{"book":1,"member":"asha"}}
POST /books/1/reservations  409 {"error":{"code":"already_reserved","message":"You already reserved this book"}}
POST /books/99/reservations 404 {"error":{"code":"not_found","message":"Book 99 not found"}}
DELETE /books/2             403 {"error":{"code":"forbidden","message":"Librarian role required"}}
DELETE /books/2             204 (no body)
DELETE /books/2             404 {"error":{"code":"not_found","message":"Book 2 not found"}}
PUT /books                  405 {"Allow":"GET, POST"} {"error":{"code":"method_not_allowed","message":"Use GET or POST"}}
GET /shelves                404 {"error":{"code":"not_found","message":"No such route"}}
```

The demonstration covers 200, 201, 204, 400, 401, 403, 404, 405, 409 and 422. Authentication is checked before authorisation, authorisation before existence, and existence before validation, so each failure returns the most useful status.
