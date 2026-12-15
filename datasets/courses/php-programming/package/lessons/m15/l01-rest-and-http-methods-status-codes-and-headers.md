## Learning objectives

By the end of this lesson you will be able to:

- describe how an HTTP request and response are structured,
- map the HTTP methods to create, read, update and delete operations on resources,
- choose correct status codes for success, client errors and server errors,
- explain safe and idempotent methods and why they matter,
- design resource-oriented URLs and JSON representations.

## What a web API is

A **web API** lets programs talk to your application over HTTP, usually exchanging JSON. A mobile app, a JavaScript front end and other servers all use the same API instead of scraping HTML pages. **REST** (Representational State Transfer) is an architectural style for such APIs built on a few ideas: everything is a **resource** identified by a URL (`/books/42`), clients act on resources with the standard HTTP **methods**, the server is **stateless** (each request carries everything needed, for example an access token) and responses describe themselves with status codes and headers.

## The structure of a request and a response

A request has a method, a path with an optional query string, headers and an optional body. A response has a status code, headers and an optional body.

```
POST /books HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer 9f2c...

{"title": "Learning PHP", "price": 30}

HTTP/1.1 201 Created
Content-Type: application/json
Location: /books/17

{"id": 17, "title": "Learning PHP", "price": 30}
```

## Methods and meaning

| Method | Typical use | Safe | Idempotent |
|---|---|---|---|
| `GET` | read a resource or a collection | yes | yes |
| `POST` | create a resource, or run an action | no | no |
| `PUT` | replace a resource completely | no | yes |
| `PATCH` | change part of a resource | no | not guaranteed |
| `DELETE` | remove a resource | no | yes |

**Safe** means the request does not change server state, so it can be cached, prefetched and retried without harm. **Idempotent** means that sending the same request twice leaves the server in the same state as sending it once (deleting an already deleted book still leaves it deleted). Clients and proxies rely on these guarantees: a network library may retry a failed `PUT` automatically but must not retry a `POST` blindly, which is why payment APIs add an `Idempotency-Key` header.

## Status codes

The first digit gives the class. Pick the most precise code; clients branch on it.

| Code | Meaning | When |
|---|---|---|
| `200 OK` | success with a body | GET, PUT, PATCH |
| `201 Created` | new resource created, `Location` header points to it | POST |
| `204 No Content` | success, nothing to return | DELETE, PUT |
| `400 Bad Request` | malformed request, invalid JSON | bad syntax |
| `401 Unauthorized` | not authenticated (missing or invalid credentials) | no/invalid token |
| `403 Forbidden` | authenticated but not allowed | wrong role |
| `404 Not Found` | resource does not exist | unknown id |
| `405 Method Not Allowed` | method not supported here, send an `Allow` header | DELETE on a read-only URL |
| `409 Conflict` | conflicts with the current state | duplicate, version clash |
| `415 Unsupported Media Type` | wrong `Content-Type` | XML sent to a JSON API |
| `422 Unprocessable Content` | well-formed but fails validation | invalid field values |
| `429 Too Many Requests` | rate limit exceeded, `Retry-After` header | throttling |
| `500 Internal Server Error` | unexpected server failure | a bug |
| `503 Service Unavailable` | temporarily down | maintenance |

## Designing URLs and representations

Use **nouns, plural, lower case**: `/books`, `/books/42`, `/books/42/reviews`; the method supplies the verb (avoid `/getBook` and `/deleteBook`). Filter, sort and page with query parameters (`/books?author=3&sort=-price&page=2`). Use consistent JSON: `camelCase` or `snake_case` keys (choose one), ISO 8601 dates (`2026-05-20T10:30:00Z`), integers for money in minor units and a uniform error format. Version the API (`/v1/books`) so you can change it without breaking existing clients.

## Content type

Send `Content-Type: application/json` with a body and read it from `php://input` (not from `$_POST`, which PHP fills only for form encodings). Reject other types with 415. Always return a JSON body with the right header, including for errors.

#### Example: Representing requests and responses as plain data

```php
<?php
declare(strict_types=1);

final class Request
{
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        public readonly array $query = [],
        public readonly array $headers = [],
        public readonly string $body = '',
    ) {}

    public function json(): array
    {
        return json_decode($this->body, true, 512, JSON_THROW_ON_ERROR);
    }
}

final class Response
{
    public function __construct(public readonly int $status, public readonly array $data = [], public readonly array $headers = []) {}

    public function __toString(): string
    {
        $reason = [200 => 'OK', 201 => 'Created', 204 => 'No Content', 400 => 'Bad Request', 404 => 'Not Found', 422 => 'Unprocessable Content'][$this->status] ?? '';
        $lines = ["HTTP/1.1 {$this->status} $reason"];
        foreach ($this->headers as $k => $v) { $lines[] = "$k: $v"; }
        if ($this->data !== []) {
            $lines[] = 'Content-Type: application/json';
            $lines[] = '';
            $lines[] = json_encode($this->data);
        }
        return implode("\n", $lines);
    }
}

$req = new Request('POST', '/books', body: '{"title":"Learning PHP","price":30}', headers: ['Content-Type' => 'application/json']);
echo $req->method, ' ', $req->path, ' ', json_encode($req->json()), "\n\n";
echo new Response(201, ['id' => 17, 'title' => 'Learning PHP'], ['Location' => '/books/17']), "\n\n";
echo new Response(204), "\n";
```

Expected output:

```text
POST /books {"title":"Learning PHP","price":30}

HTTP/1.1 201 Created
Location: /books/17
Content-Type: application/json

{"id":17,"title":"Learning PHP"}

HTTP/1.1 204 No Content
```

Plain value objects make the request/response cycle visible and testable without a web server. The `Response` class renders the wire format: status line, headers, a blank line and the JSON body.

#### Example: Choosing a status code from the situation

```php
<?php
declare(strict_types=1);

function status_for(string $method, bool $authenticated, bool $allowed, bool $exists, bool $validJson, bool $valid, bool $conflict): int
{
    if (!$authenticated) { return 401; }
    if (!$allowed) { return 403; }
    if (!$exists && $method !== 'POST') { return 404; }
    if (in_array($method, ['POST', 'PUT', 'PATCH'], true)) {
        if (!$validJson) { return 400; }
        if (!$valid) { return 422; }
        if ($conflict) { return 409; }
    }
    return match ($method) {
        'POST' => 201,
        'DELETE' => 204,
        default => 200,
    };
}

$cases = [
    ['GET', true, true, true, true, true, false],
    ['GET', false, true, true, true, true, false],
    ['DELETE', true, false, true, true, true, false],
    ['GET', true, true, false, true, true, false],
    ['POST', true, true, false, false, true, false],
    ['POST', true, true, false, true, false, false],
    ['POST', true, true, false, true, true, true],
    ['POST', true, true, false, true, true, false],
    ['DELETE', true, true, true, true, true, false],
];
foreach ($cases as $c) {
    printf("%-6s auth=%d allowed=%d exists=%d json=%d valid=%d conflict=%d -> %d\n", $c[0], $c[1], $c[2], $c[3], $c[4], $c[5], $c[6], status_for(...$c));
}
```

Expected output:

```text
GET    auth=1 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 200
GET    auth=0 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 401
DELETE auth=1 allowed=0 exists=1 json=1 valid=1 conflict=0 -> 403
GET    auth=1 allowed=1 exists=0 json=1 valid=1 conflict=0 -> 404
POST   auth=1 allowed=1 exists=0 json=0 valid=1 conflict=0 -> 400
POST   auth=1 allowed=1 exists=0 json=1 valid=0 conflict=0 -> 422
POST   auth=1 allowed=1 exists=0 json=1 valid=1 conflict=1 -> 409
POST   auth=1 allowed=1 exists=0 json=1 valid=1 conflict=0 -> 201
DELETE auth=1 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 204
```

The order of the checks matters: authentication (401) before authorisation (403), existence (404) before body checks, a syntax problem (400) before a validation problem (422), and only then conflicts (409).

#### Example: Safe and idempotent: repeating requests

```php
<?php
declare(strict_types=1);

$store = [7 => ['id' => 7, 'title' => 'Old', 'views' => 0]];
$nextId = 100;

function put(array &$store, int $id, array $doc): int
{
    $created = !isset($store[$id]);
    $store[$id] = ['id' => $id] + $doc;
    return $created ? 201 : 200;
}

function delete(array &$store, int $id): int
{
    $existed = isset($store[$id]);
    unset($store[$id]);
    return $existed ? 204 : 404;
}

function post(array &$store, int &$nextId, array $doc): int
{
    $store[$nextId] = ['id' => $nextId] + $doc;
    return $nextId++;
}

echo 'PUT twice: ', put($store, 7, ['title' => 'New', 'views' => 0]), ' ', put($store, 7, ['title' => 'New', 'views' => 0]), ' (same state, items: ', count($store), ")\n";
echo 'DELETE twice: ', delete($store, 7), ' ', delete($store, 7), " (still gone)\n";
echo 'POST twice: ', post($store, $nextId, ['title' => 'X']), ' ', post($store, $nextId, ['title' => 'X']), ' (two resources, items: ', count($store), ")\n";
```

Expected output:

```text
PUT twice: 200 200 (same state, items: 1)
DELETE twice: 204 404 (still gone)
POST twice: 100 101 (two resources, items: 2)
```

Repeating `PUT` or `DELETE` leaves the same final state (idempotent), although the status code of the repeated `DELETE` can differ. Repeating `POST` creates a second resource, which is why a retried payment needs an idempotency key.

## Common mistakes

- Returning `200 OK` with an error message in the body instead of an error status.
- Using GET for actions that change data.
- Using verbs in URLs (`/createUser`) instead of resources and methods.
- Confusing 401 (who are you?) with 403 (you may not).
- Returning HTML error pages from a JSON API.
- Reading JSON from `$_POST`, which is empty for `application/json` requests.
