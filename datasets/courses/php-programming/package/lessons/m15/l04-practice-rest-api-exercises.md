## Learning objectives

- Apply HTTP semantics, routing, validation and security to realistic API tasks.
- Debug typical mistakes in status codes and JSON handling.

## Beginner

**B1.** Write `reason_phrase(int $status): string` for the codes 200, 201, 204, 400, 401, 403, 404, 409, 422, 429 and 500.

**B2.** Write `json_response(int $status, array $data): string` that returns the status line, the `Content-Type` header and the encoded body.

## Intermediate

**I1.** Extend the router example with a `PUT /books/{id}` route that returns 404 for unknown ids and 422 for invalid bodies.

**I2.** Write `parse_bearer(?string $header): ?string` returning the token or `null` for missing or malformed headers.

## Advanced

**A1.** Implement optimistic concurrency with `ETag` and `If-Match`: `GET` returns an `ETag` (a hash of the resource), `PUT` requires `If-Match` and answers `412 Precondition Failed` when the resource changed meanwhile and `428 Precondition Required` when the header is absent.

## Debugging exercise

```php
header('Content-Type: application/json');
echo json_encode($data);
http_response_code(201);
```

**What is wrong?** The status code is set after the body has been sent. Headers (and the status) must be sent first; once output starts, `http_response_code` has no effect (and `header()` would fail). Set the code and the headers before the first `echo`.

## Real-world scenario: task API

A to-do application stores tasks with a title and a `done` flag. Implement `GET /tasks?done=true`, `POST /tasks`, `PATCH /tasks/{id}` (only the fields sent change) and `DELETE /tasks/{id}` with correct status codes and validation.

#### Example: B1/B2 solution

```php
<?php
declare(strict_types=1);

function reason_phrase(int $status): string
{
    return match ($status) {
        200 => 'OK', 201 => 'Created', 204 => 'No Content',
        400 => 'Bad Request', 401 => 'Unauthorized', 403 => 'Forbidden', 404 => 'Not Found',
        409 => 'Conflict', 422 => 'Unprocessable Content', 429 => 'Too Many Requests',
        500 => 'Internal Server Error',
        default => throw new InvalidArgumentException("Unsupported status $status"),
    };
}

function json_response(int $status, array $data): string
{
    return "HTTP/1.1 $status " . reason_phrase($status) . "\nContent-Type: application/json\n\n" . json_encode($data, JSON_THROW_ON_ERROR);
}

echo json_response(201, ['id' => 5]), "\n";
echo json_response(404, ['error' => 'Not found']), "\n";
try {
    reason_phrase(418);
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
```

Expected output:

```text
HTTP/1.1 201 Created
Content-Type: application/json

{"id":5}
HTTP/1.1 404 Not Found
Content-Type: application/json

{"error":"Not found"}
Unsupported status 418
```

`match` without a matching arm would throw `UnhandledMatchError`; the explicit `default` throws a clearer exception.

#### Example: I1/I2 solution

```php
<?php
declare(strict_types=1);

function parse_bearer(?string $header): ?string
{
    if ($header === null || preg_match('/^Bearer ([A-Za-z0-9\-._~+\/]+=*)$/', $header, $m) !== 1) {
        return null;
    }
    return $m[1];
}

function put_book(array &$books, int $id, string $body): array
{
    if (!isset($books[$id])) { return [404, ['error' => 'Book not found']]; }
    $doc = json_decode($body, true);
    if (!is_array($doc) || trim((string) ($doc['title'] ?? '')) === '') {
        return [422, ['error' => 'title is required']];
    }
    $books[$id] = ['id' => $id, 'title' => trim($doc['title'])];
    return [200, $books[$id]];
}

foreach ([null, 'Basic abc', 'Bearer', 'Bearer abc.def-123'] as $h) {
    var_dump(parse_bearer($h));
}
$books = [1 => ['id' => 1, 'title' => 'Old']];
foreach ([[1, '{"title":" New "}'], [9, '{"title":"x"}'], [1, '{"title":""}'], [1, 'nonsense']] as [$id, $body]) {
    [$s, $out] = put_book($books, $id, $body);
    echo $s, ' ', json_encode($out), "\n";
}
```

Expected output:

```text
NULL
NULL
NULL
string(11) "abc.def-123"
200 {"id":1,"title":"New"}
404 {"error":"Book not found"}
422 {"error":"title is required"}
422 {"error":"title is required"}
```

The existence check comes first (404), then validation (422). The bearer parser accepts only the exact `Bearer <token>` shape.

#### Example: A1 solution: ETag and If-Match

```php
<?php
declare(strict_types=1);

function etag(array $doc): string
{
    return '"' . substr(sha1(json_encode($doc)), 0, 12) . '"';
}

function get_doc(array $store, int $id): array
{
    return [200, ['ETag' => etag($store[$id])], $store[$id]];
}

function put_doc(array &$store, int $id, array $new, ?string $ifMatch): array
{
    if ($ifMatch === null) { return [428, [], ['error' => 'If-Match header required']]; }
    if ($ifMatch !== etag($store[$id])) { return [412, [], ['error' => 'Resource changed, fetch it again']]; }
    $store[$id] = ['id' => $id] + $new;
    return [200, ['ETag' => etag($store[$id])], $store[$id]];
}

$store = [1 => ['id' => 1, 'title' => 'Draft']];
[, $h1] = get_doc($store, 1);                       // client A reads
[, $h2] = get_doc($store, 1);                       // client B reads the same version
[$s, $headers] = put_doc($store, 1, ['title' => 'A edit'], $h1['ETag']);
echo "A: $s\n";
[$s, , $body] = put_doc($store, 1, ['title' => 'B edit'], $h2['ETag']);
echo "B: $s ", json_encode($body), "\n";
[$s] = put_doc($store, 1, ['title' => 'C'], null);
echo "no header: $s\n";
[$s] = put_doc($store, 1, ['title' => 'B retry'], $headers['ETag']);
echo "B after refetch: $s\n";
```

Expected output:

```text
A: 200
B: 412 {"error":"Resource changed, fetch it again"}
no header: 428
B after refetch: 200
```

Client B's `If-Match` value is out of date after client A saved, so the update is refused with 412 instead of silently overwriting A's change (the lost update problem). A request without the header gets 428.

#### Example: Scenario solution: task API

```php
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
```

Expected output:

```text
POST /tasks     201 {"id":1,"title":"Write module","done":false}
POST /tasks     201 {"id":2,"title":"Review quiz","done":false}
POST /tasks     422 {"error":"title is required"}
PATCH /tasks/1  200 {"id":1,"title":"Write module","done":true}
GET /tasks      200 [{"id":1,"title":"Write module","done":true}]
GET /tasks      400 {"error":"done must be true or false"}
DELETE /tasks/2 204 (no body)
PATCH /tasks/2  404 {"error":"Task not found"}
GET /tasks      200 [{"id":1,"title":"Write module","done":true}]
```

`PATCH` changes only the fields that were sent. The `done` filter converts the query text to a boolean and answers 400 for nonsense; deleting a task makes later requests for it return 404.
