"""PHP-101 Module 15: REST APIs and HTTP status codes."""

from h import A, C, L, MOD, Q, links

L1 = L("REST and HTTP: Methods, Status Codes and Headers", 45, r"""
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
""", code=[
    C("Representing requests and responses as plain data", r"""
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
""", r"""
POST /books {"title":"Learning PHP","price":30}

HTTP/1.1 201 Created
Location: /books/17
Content-Type: application/json

{"id":17,"title":"Learning PHP"}

HTTP/1.1 204 No Content
""", "Plain value objects make the request/response cycle visible and testable without a web server. The `Response` class renders the wire format: status line, headers, a blank line and the JSON body."),
    C("Choosing a status code from the situation", r"""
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
""", r"""
GET    auth=1 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 200
GET    auth=0 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 401
DELETE auth=1 allowed=0 exists=1 json=1 valid=1 conflict=0 -> 403
GET    auth=1 allowed=1 exists=0 json=1 valid=1 conflict=0 -> 404
POST   auth=1 allowed=1 exists=0 json=0 valid=1 conflict=0 -> 400
POST   auth=1 allowed=1 exists=0 json=1 valid=0 conflict=0 -> 422
POST   auth=1 allowed=1 exists=0 json=1 valid=1 conflict=1 -> 409
POST   auth=1 allowed=1 exists=0 json=1 valid=1 conflict=0 -> 201
DELETE auth=1 allowed=1 exists=1 json=1 valid=1 conflict=0 -> 204
""", "The order of the checks matters: authentication (401) before authorisation (403), existence (404) before body checks, a syntax problem (400) before a validation problem (422), and only then conflicts (409)."),
    C("Safe and idempotent: repeating requests", r"""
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
""", r"""
PUT twice: 200 200 (same state, items: 1)
DELETE twice: 204 404 (still gone)
POST twice: 100 101 (two resources, items: 2)
""", "Repeating `PUT` or `DELETE` leaves the same final state (idempotent), although the status code of the repeated `DELETE` can differ. Repeating `POST` creates a second resource, which is why a retried payment needs an idempotency key."),
], after=r"""
## Common mistakes

- Returning `200 OK` with an error message in the body instead of an error status.
- Using GET for actions that change data.
- Using verbs in URLs (`/createUser`) instead of resources and methods.
- Confusing 401 (who are you?) with 403 (you may not).
- Returning HTML error pages from a JSON API.
- Reading JSON from `$_POST`, which is empty for `application/json` requests.
""", links=links("mdn_methods", "mdn_status", "traversy_rest", "owasp_rest"))

L2 = L("Building a REST API: Front Controller, Router and JSON Handlers", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- implement a front controller that sends every request through one entry point,
- write a router that matches methods and URL patterns with parameters,
- build handlers that validate JSON input and return consistent JSON responses,
- produce uniform error responses and map exceptions to status codes,
- run the API with the built-in server and test it with `curl`.

## The front controller

Instead of one PHP file per URL, a **front controller** (`public/index.php`) receives every request, loads the application and hands the request to a router. The web server is configured to rewrite all URLs to that file; with the built-in server a *router script* does the same: `php -S localhost:8000 -t public public/index.php`. Only the `public` folder is exposed, so source code, configuration and secrets stay outside the web root.

## The router

A router stores a table of **routes**, each with a method, a URL pattern and a handler. Patterns contain named parameters (`/books/{id}`) that are converted to regular expressions. The router finds the first route whose method and pattern match and calls its handler with the parameters. If the path matches a pattern but not the method it answers `405 Method Not Allowed` with an `Allow` header; if nothing matches it answers `404`. Mature projects use a library (FastRoute, Symfony Routing), but writing a small one once teaches what they do.

## Handlers and the response

A handler receives the request and returns a response. Keep handlers thin: validate input, call the code that holds the business rules, build the response. For output use one helper that sets the status, `Content-Type: application/json` and the JSON body, and always pass `JSON_THROW_ON_ERROR`. Decode the body with `json_decode` and answer `400` for invalid JSON; check the fields and answer `422` with the list of problems.

## A uniform error format

Clients can only handle errors well if all errors look the same. A simple convention: `{"error": {"code": "validation_failed", "message": "...", "details": {...}}}`. The standard **Problem Details** (RFC 9457) defines a similar `application/problem+json` format. Map exceptions to responses in one place: a domain `NotFound` becomes 404, a validation exception 422, anything unexpected 500 with a generic message (log the details, never return them).

## Testing without a server

Because the router takes a request object and returns a response object, you can test the whole API by calling it as a function. The examples below do exactly that with an in-memory book store. To try the same code over HTTP, put the classes in files, add `public/index.php` that builds the `Request` from `$_SERVER` and `php://input`, send the response with `http_response_code()` and `header()`, start `php -S localhost:8000 -t public public/index.php` and call it with `curl -i http://localhost:8000/books`.
""", code=[
    C("A small router with parameters and 404/405", r"""
<?php
declare(strict_types=1);

final class Router
{
    /** @var list<array{string,string,callable}> */
    private array $routes = [];

    public function add(string $method, string $pattern, callable $handler): void
    {
        $regex = '#^' . preg_replace('#\{(\w+)\}#', '(?P<$1>[^/]+)', $pattern) . '$#';
        $this->routes[] = [$method, $regex, $handler];
    }

    /** @return array{int, array} [status, body] */
    public function dispatch(string $method, string $path): array
    {
        $allowed = [];
        foreach ($this->routes as [$m, $regex, $handler]) {
            if (preg_match($regex, $path, $matches) === 1) {
                if ($m === $method) {
                    $params = array_filter($matches, 'is_string', ARRAY_FILTER_USE_KEY);
                    return [200, $handler($params)];
                }
                $allowed[] = $m;
            }
        }
        if ($allowed !== []) { return [405, ['error' => 'Method not allowed', 'allow' => implode(', ', $allowed)]]; }
        return [404, ['error' => 'Not found']];
    }
}

$r = new Router();
$r->add('GET', '/books', fn () => ['books' => ['Learning PHP', 'PHP Security']]);
$r->add('GET', '/books/{id}', fn (array $p) => ['id' => (int) $p['id']]);
$r->add('DELETE', '/books/{id}', fn (array $p) => ['deleted' => (int) $p['id']]);

foreach ([['GET', '/books'], ['GET', '/books/42'], ['POST', '/books/42'], ['GET', '/authors'], ['DELETE', '/books/7']] as [$m, $p]) {
    [$status, $body] = $r->dispatch($m, $p);
    echo str_pad("$m $p", 18), $status, ' ', json_encode($body), "\n";
}
""", r"""
GET /books        200 {"books":["Learning PHP","PHP Security"]}
GET /books/42     200 {"id":42}
POST /books/42    405 {"error":"Method not allowed","allow":"GET, DELETE"}
GET /authors      404 {"error":"Not found"}
DELETE /books/7   200 {"deleted":7}
""", "`{id}` becomes a named capture group. A known path with the wrong method answers 405 and lists the allowed methods, an unknown path answers 404."),
    C("A complete in-memory books API", r"""
<?php
declare(strict_types=1);

final class NotFound extends RuntimeException {}
final class ValidationFailed extends RuntimeException
{
    public function __construct(public readonly array $details) { parent::__construct('Validation failed'); }
}

final class BookApi
{
    private array $books = [];
    private int $nextId = 1;

    public function handle(string $method, string $path, string $body = ''): array
    {
        try {
            return match (true) {
                $method === 'GET' && $path === '/books' => [200, ['data' => array_values($this->books)]],
                $method === 'POST' && $path === '/books' => $this->create($body),
                preg_match('#^/books/(\d+)$#', $path, $m) === 1 => $this->one($method, (int) $m[1], $body),
                default => [404, ['error' => ['code' => 'not_found', 'message' => 'No such route']]],
            };
        } catch (NotFound $e) {
            return [404, ['error' => ['code' => 'not_found', 'message' => $e->getMessage()]]];
        } catch (ValidationFailed $e) {
            return [422, ['error' => ['code' => 'validation_failed', 'message' => $e->getMessage(), 'details' => $e->details]]];
        } catch (JsonException) {
            return [400, ['error' => ['code' => 'invalid_json', 'message' => 'Body is not valid JSON']]];
        }
    }

    private function create(string $body): array
    {
        $doc = $this->validate(json_decode($body, true, 512, JSON_THROW_ON_ERROR));
        $book = ['id' => $this->nextId++] + $doc;
        $this->books[$book['id']] = $book;
        return [201, ['data' => $book]];
    }

    private function one(string $method, int $id, string $body): array
    {
        $book = $this->books[$id] ?? throw new NotFound("Book $id not found");
        return match ($method) {
            'GET' => [200, ['data' => $book]],
            'PUT' => [200, ['data' => $this->books[$id] = ['id' => $id] + $this->validate(json_decode($body, true, 512, JSON_THROW_ON_ERROR))]],
            'DELETE' => (function () use ($id) { unset($this->books[$id]); return [204, []]; })(),
            default => [405, ['error' => ['code' => 'method_not_allowed', 'message' => 'Use GET, PUT or DELETE']]],
        };
    }

    private function validate(mixed $doc): array
    {
        $errors = [];
        if (!is_array($doc)) { throw new ValidationFailed(['body' => 'must be a JSON object']); }
        $title = trim((string) ($doc['title'] ?? ''));
        $price = $doc['price'] ?? null;
        if ($title === '' || mb_strlen($title) > 100) { $errors['title'] = 'required, at most 100 characters'; }
        if (!is_int($price) || $price < 0) { $errors['price'] = 'must be a non-negative integer (cents)'; }
        if ($errors !== []) { throw new ValidationFailed($errors); }
        return ['title' => $title, 'price' => $price];
    }
}

$api = new BookApi();
$calls = [
    ['POST', '/books', '{"title":"Learning PHP","price":3000}'],
    ['POST', '/books', '{"title":"","price":-5}'],
    ['POST', '/books', '{broken'],
    ['GET', '/books/1', ''],
    ['PUT', '/books/1', '{"title":"Learning PHP 8","price":3500}'],
    ['GET', '/books', ''],
    ['DELETE', '/books/1', ''],
    ['GET', '/books/1', ''],
    ['PATCH', '/books', ''],
];
foreach ($calls as [$m, $p, $b]) {
    [$status, $out] = $api->handle($m, $p, $b);
    echo str_pad("$m $p", 16), $status, ' ', $out === [] ? '(no body)' : json_encode($out), "\n";
}
""", r"""
POST /books     201 {"data":{"id":1,"title":"Learning PHP","price":3000}}
POST /books     422 {"error":{"code":"validation_failed","message":"Validation failed","details":{"title":"required, at most 100 characters","price":"must be a non-negative integer (cents)"}}}
POST /books     400 {"error":{"code":"invalid_json","message":"Body is not valid JSON"}}
GET /books/1    200 {"data":{"id":1,"title":"Learning PHP","price":3000}}
PUT /books/1    200 {"data":{"id":1,"title":"Learning PHP 8","price":3500}}
GET /books      200 {"data":[{"id":1,"title":"Learning PHP 8","price":3500}]}
DELETE /books/1 204 (no body)
GET /books/1    404 {"error":{"code":"not_found","message":"Book 1 not found"}}
PATCH /books    404 {"error":{"code":"not_found","message":"No such route"}}
""", "One method takes the request and returns `[status, body]`. Success paths return 200, 201 or 204; the `catch` blocks map domain exceptions to 404, 422 and 400 in a single place, and every error uses the same JSON shape."),
    C("Running the API over HTTP (instructions)", r"""
<?php
// public/index.php  -- run with: php -S localhost:8000 -t public public/index.php
declare(strict_types=1);

require __DIR__ . '/../src/BookApi.php';

$method = $_SERVER['REQUEST_METHOD'];
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$body = file_get_contents('php://input');

[$status, $payload] = (new BookApi())->handle($method, $path, $body);

http_response_code($status);
header('Content-Type: application/json');
if ($payload !== []) {
    echo json_encode($payload, JSON_THROW_ON_ERROR);
}
""", norun="needs a web server: start it with `php -S localhost:8000 -t public public/index.php` and call it with curl, for example `curl -i -X POST localhost:8000/books -H 'Content-Type: application/json' -d '{\"title\":\"Learning PHP\",\"price\":3000}'`"),
], after=r"""
## Common mistakes

- Letting PHP warnings or HTML error pages leak into a JSON response (turn `display_errors` off).
- Reading the body from `$_POST` instead of `php://input`.
- Putting all logic in the front controller; keep it to translating HTTP to calls and back.
- Returning different error formats from different handlers.
- Returning stack traces or SQL errors to clients.
- Forgetting `Content-Type: application/json` on the response.
""", links=links("header", "json", "traversy_restapi", "mdn_status"))

L3 = L("API Design in Practice: Pagination, Authentication, CORS and Limits", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- paginate, filter and sort collections safely,
- authenticate API clients with bearer tokens and compare tokens in constant time,
- explain CORS and send the right headers,
- implement a simple rate limiter and return 429 with `Retry-After`,
- version and document an API.

## Collections: pagination, filtering, sorting

Returning an unbounded list is a performance and denial-of-service problem. Always page results: `?page=2&per_page=20` (offset-based, simple) or `?after=cursor` (cursor-based, stable when data changes). Enforce a maximum page size, default it, and include paging metadata in the response (`total`, `page`, `per_page`, and a `next` link). Filtering uses query parameters that you validate against an allow list of fields; sorting accepts a field and direction, again from an allow list, so a client can never inject SQL through `?sort=`.

## Authentication

Stateless APIs authenticate every request. The common scheme is an **access token** sent in the header `Authorization: Bearer <token>`. Tokens are either random strings looked up in a database (opaque tokens, easy to revoke) or signed tokens such as JWTs (verified without a lookup, harder to revoke). Whichever you use: always require HTTPS, generate tokens with `random_bytes`, store only a **hash** of opaque tokens (like passwords), give tokens an expiry, and compare with `hash_equals`. Return `401` with a `WWW-Authenticate: Bearer` header when the token is missing or invalid and `403` when it is valid but lacks the permission.

## CORS

Browsers block a page on `https://app.example` from reading responses of `https://api.example` unless the API opts in with **CORS** headers. For simple cases send `Access-Control-Allow-Origin` with the exact allowed origin (not `*` when credentials are used), `Access-Control-Allow-Methods` and `Access-Control-Allow-Headers`. Browsers first send an `OPTIONS` **preflight** request for non-simple requests (JSON bodies, custom headers); answer it with `204` and the headers. CORS protects users of browsers; it is not an authentication mechanism and does not stop other programs from calling your API.

## Rate limiting

A limit such as 100 requests per minute per token or IP protects the API from abuse and accidents. A **fixed window** counter is the simplest: count requests per window and refuse the excess with `429 Too Many Requests` and a `Retry-After` header. Production systems keep the counters in Redis or a similar shared store.

## Versioning and documentation

Put the version in the path (`/v1/`) or a header, and never change the meaning of existing fields inside a version; add new fields instead, because clients ignore what they do not know. Describe the API with an **OpenAPI** document so that humans and tools can read it, and keep examples in it.

## Security checklist

Validate every input, use prepared statements, return only the fields the client needs (never password hashes), log requests with an id for tracing, limit body sizes, and set `X-Content-Type-Options: nosniff`.
""", code=[
    C("Pagination with metadata and an allow-listed sort", r"""
<?php
declare(strict_types=1);

function paginate(array $items, array $query): array
{
    $perPage = min(max((int) ($query['per_page'] ?? 3), 1), 50);
    $page = max((int) ($query['page'] ?? 1), 1);
    $sortKeys = ['title', 'price'];
    $sort = in_array($query['sort'] ?? '', $sortKeys, true) ? $query['sort'] : 'title';
    $desc = ($query['dir'] ?? 'asc') === 'desc';

    usort($items, fn ($a, $b) => $desc ? $b[$sort] <=> $a[$sort] : $a[$sort] <=> $b[$sort]);
    $total = count($items);
    $slice = array_slice($items, ($page - 1) * $perPage, $perPage);

    return [
        'data' => array_column($slice, 'title'),
        'meta' => ['total' => $total, 'page' => $page, 'per_page' => $perPage, 'pages' => (int) ceil($total / $perPage)],
        'next' => $page * $perPage < $total ? '/books?page=' . ($page + 1) . '&per_page=' . $perPage : null,
    ];
}

$books = [
    ['title' => 'Alpha', 'price' => 30], ['title' => 'Delta', 'price' => 10], ['title' => 'Bravo', 'price' => 25],
    ['title' => 'Echo', 'price' => 15], ['title' => 'Charlie', 'price' => 40],
];
echo json_encode(paginate($books, ['per_page' => '2'])), "\n";
echo json_encode(paginate($books, ['per_page' => '2', 'page' => '3'])), "\n";
echo json_encode(paginate($books, ['sort' => 'price', 'dir' => 'desc', 'per_page' => '100'])), "\n";
echo json_encode(paginate($books, ['sort' => 'password; DROP TABLE x'])['data']), "\n";
""", r"""
{"data":["Alpha","Bravo"],"meta":{"total":5,"page":1,"per_page":2,"pages":3},"next":"\/books?page=2&per_page=2"}
{"data":["Echo"],"meta":{"total":5,"page":3,"per_page":2,"pages":3},"next":null}
{"data":["Charlie","Alpha","Bravo","Echo","Delta"],"meta":{"total":5,"page":1,"per_page":50,"pages":1},"next":null}
["Alpha","Bravo","Charlie"]
""", "The page size is clamped between 1 and 50, an invalid sort field falls back to `title`, and every response says how many pages exist and where the next one is."),
    C("Bearer token authentication with hashed tokens", r"""
<?php
declare(strict_types=1);

final class TokenAuth
{
    /** @var array<string, array{user:string, scopes:list<string>, expires:int}> hash => record */
    private array $tokens = [];

    public function issue(string $user, array $scopes, int $expires): string
    {
        $token = bin2hex(random_bytes(24));
        $this->tokens[hash('sha256', $token)] = ['user' => $user, 'scopes' => $scopes, 'expires' => $expires];
        return $token;
    }

    /** @return array{int, string} status and message */
    public function check(?string $header, string $scope, int $now): array
    {
        if ($header === null || !str_starts_with($header, 'Bearer ')) {
            return [401, 'Missing bearer token'];
        }
        $hash = hash('sha256', substr($header, 7));
        foreach ($this->tokens as $stored => $record) {
            if (hash_equals($stored, $hash)) {
                if ($record['expires'] < $now) { return [401, 'Token expired']; }
                return in_array($scope, $record['scopes'], true) ? [200, "OK for {$record['user']}"] : [403, 'Missing scope ' . $scope];
            }
        }
        return [401, 'Invalid token'];
    }
}

$auth = new TokenAuth();
$token = $auth->issue('asha', ['books:read'], 2000);
foreach ([
    [null, 'books:read', 1000],
    ['Bearer ' . $token, 'books:read', 1000],
    ['Bearer ' . $token, 'books:write', 1000],
    ['Bearer ' . $token, 'books:read', 3000],
    ['Bearer wrong-token', 'books:read', 1000],
] as [$header, $scope, $now]) {
    [$status, $message] = $auth->check($header, $scope, $now);
    echo "$status $message\n";
}
""", r"""
401 Missing bearer token
200 OK for asha
403 Missing scope books:write
401 Token expired
401 Invalid token
""", "Only the SHA-256 hash of each token is stored, so a stolen database does not reveal usable tokens. The result distinguishes 401 (not authenticated or expired) from 403 (authenticated but missing the scope)."),
    C("Rate limiting and CORS preflight", r"""
<?php
declare(strict_types=1);

final class RateLimiter
{
    private array $counts = [];

    public function __construct(private int $limit, private int $window) {}

    /** @return array{int, array<string,string>} */
    public function hit(string $client, int $now): array
    {
        $bucket = intdiv($now, $this->window);
        $key = "$client:$bucket";
        $this->counts[$key] = ($this->counts[$key] ?? 0) + 1;
        $remaining = max(0, $this->limit - $this->counts[$key]);
        $headers = ['X-RateLimit-Limit' => (string) $this->limit, 'X-RateLimit-Remaining' => (string) $remaining];
        if ($this->counts[$key] > $this->limit) {
            $headers['Retry-After'] = (string) ((($bucket + 1) * $this->window) - $now);
            return [429, $headers];
        }
        return [200, $headers];
    }
}

function cors_headers(string $origin, array $allowed): array
{
    if (!in_array($origin, $allowed, true)) { return []; }
    return [
        'Access-Control-Allow-Origin' => $origin,
        'Access-Control-Allow-Methods' => 'GET, POST, PUT, DELETE',
        'Access-Control-Allow-Headers' => 'Authorization, Content-Type',
        'Vary' => 'Origin',
    ];
}

$limiter = new RateLimiter(3, 60);
foreach ([0, 5, 10, 15, 59, 60] as $t) {
    [$status, $h] = $limiter->hit('client-1', $t);
    echo "t=$t $status remaining={$h['X-RateLimit-Remaining']}", isset($h['Retry-After']) ? " retry-after={$h['Retry-After']}" : '', "\n";
}
echo json_encode(cors_headers('https://app.example', ['https://app.example'])), "\n";
echo json_encode(cors_headers('https://evil.example', ['https://app.example'])), "\n";
""", r"""
t=0 200 remaining=2
t=5 200 remaining=1
t=10 200 remaining=0
t=15 429 remaining=0 retry-after=45
t=59 429 remaining=0 retry-after=1
t=60 200 remaining=2
{"Access-Control-Allow-Origin":"https:\/\/app.example","Access-Control-Allow-Methods":"GET, POST, PUT, DELETE","Access-Control-Allow-Headers":"Authorization, Content-Type","Vary":"Origin"}
[]
""", "A fixed window of 60 seconds allows 3 requests; the fourth and fifth requests within the window get 429 with the number of seconds until the window ends, and the counter restarts at second 60. Only an origin from the allow list receives CORS headers."),
], after=r"""
## Common mistakes

- Returning every record in one response.
- Using `Access-Control-Allow-Origin: *` together with cookies or credentials.
- Storing bearer tokens in clear text or comparing them with `==`.
- Putting tokens or secrets in query strings, which end up in logs.
- Changing the shape of an existing response without a new version.
- Treating CORS as a security feature for the server.
""", links=links("owasp_rest", "mdn_status", "random_bytes", "hash_equals"))

practice = L("Practice: REST API Exercises", 60, r"""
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
""", code=[
    C("B1/B2 solution", r"""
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
""", r"""
HTTP/1.1 201 Created
Content-Type: application/json

{"id":5}
HTTP/1.1 404 Not Found
Content-Type: application/json

{"error":"Not found"}
Unsupported status 418
""", "`match` without a matching arm would throw `UnhandledMatchError`; the explicit `default` throws a clearer exception."),
    C("I1/I2 solution", r"""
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
""", r"""
NULL
NULL
NULL
string(11) "abc.def-123"
200 {"id":1,"title":"New"}
404 {"error":"Book not found"}
422 {"error":"title is required"}
422 {"error":"title is required"}
""", "The existence check comes first (404), then validation (422). The bearer parser accepts only the exact `Bearer <token>` shape."),
    C("A1 solution: ETag and If-Match", r"""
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
""", r"""
A: 200
B: 412 {"error":"Resource changed, fetch it again"}
no header: 428
B after refetch: 200
""", "Client B's `If-Match` value is out of date after client A saved, so the update is refused with 412 instead of silently overwriting A's change (the lost update problem). A request without the header gets 428."),
    C("Scenario solution: task API", r"""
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
""", r"""
POST /tasks     201 {"id":1,"title":"Write module","done":false}
POST /tasks     201 {"id":2,"title":"Review quiz","done":false}
POST /tasks     422 {"error":"title is required"}
PATCH /tasks/1  200 {"id":1,"title":"Write module","done":true}
GET /tasks      200 [{"id":1,"title":"Write module","done":true}]
GET /tasks      400 {"error":"done must be true or false"}
DELETE /tasks/2 204 (no body)
PATCH /tasks/2  404 {"error":"Task not found"}
GET /tasks      200 [{"id":1,"title":"Write module","done":true}]
""", "`PATCH` changes only the fields that were sent. The `done` filter converts the query text to a boolean and answers 400 for nonsense; deleting a task makes later requests for it return 404."),
])

quiz = L("Quiz: REST APIs and HTTP", 20, r"""
## Learning objectives

- Check your understanding of HTTP semantics, status codes and API design.
- Explain the reason behind each design rule, not only the rule itself.
""", quiz=[
    Q("mcq", "Which status code should a successful `POST` that creates a resource return?", 1,
      "`201 Created`, normally with a `Location` header pointing to the new resource.",
      options=["200 OK", "201 Created", "204 No Content", "302 Found"]),
    Q("truefalse", "A `GET` request may change data on the server as long as the URL is secret.", False,
      "GET must be safe: caches, crawlers and prefetchers may call it at any time."),
    Q("mcq", "A client sends valid JSON but the `price` is negative. Which status fits best?", 2,
      "The syntax is fine but the content violates the rules: `422 Unprocessable Content`.",
      options=["400", "404", "422", "500"]),
    Q("multi", "Which methods are idempotent?", [0, 1, 3],
      "`PUT`, `DELETE`, `GET` (and `HEAD`) are idempotent; `POST` creates a new resource each time.",
      options=["PUT", "DELETE", "POST", "GET"]),
    Q("fill", "A missing or invalid bearer token should return status ___ with a `WWW-Authenticate` header.", "401",
      "401 means the client is not authenticated; 403 means authenticated but not allowed."),
    Q("debug", "An API returns `200 OK` with `{\"error\":\"not found\"}` when a book is missing. What is wrong?", "The status code says success although the request failed; it must be `404 Not Found`.",
      "Clients and monitoring tools rely on the status code."),
    Q("short", "Why must a JSON API read the request body from `php://input`?", "PHP fills `$_POST` only for form-encoded bodies, not for `application/json`.",
      "`file_get_contents('php://input')` returns the raw body for `json_decode`."),
    Q("truefalse", "Setting `Access-Control-Allow-Origin` protects the API from non-browser clients.", False,
      "CORS is enforced by browsers only; the server must still authenticate and authorise every request."),
    Q("output", "What does the router answer for `POST /books/5` when only `GET /books/{id}` exists?", "405",
      "The path matches but the method does not: `405 Method Not Allowed` with an `Allow` header.",
      code="// routes: GET /books/{id}\n// request: POST /books/5"),
])

assignment = L("Assignment: Library REST API", 70, r"""
## Learning objectives

- Design and implement a small, secure, well-behaved REST API that can be tested as a function.
- Apply authentication, validation, pagination and uniform errors in one deliverable.

## Context

A school library wants a JSON API for its catalogue so that a mobile app can search and reserve books. You will implement the API as a class whose `handle()` method takes the method, path, query, headers and body, and returns the status, the headers and the JSON data. Treat it as a real API: every error path must return the right status and a consistent error body.
""", assignment=A(
    "Library REST API",
    r"""
Implement an in-memory REST API for books and reservations with token authentication.
""",
    [
        "`GET /books` (public) supports `q` (title search), `sort` (`title` or `year`, allow list), `page` and `per_page` (max 20) and returns `data` and `meta`.",
        "`POST /books` requires a bearer token with the `librarian` role; validates `title` (required) and `year` (integer 1400-2100); returns 201 with a `Location` header.",
        "`POST /books/{id}/reservations` requires any valid token, returns 201, 404 for an unknown book and 409 if the member already reserved the book.",
        "`DELETE /books/{id}` requires the librarian role and returns 204; 403 for other roles, 401 without a token.",
        "All errors use `{\"error\": {\"code\": ..., \"message\": ...}}`; invalid JSON is 400; wrong method on a known path is 405 with `Allow`.",
        "Demonstrate at least twelve requests covering every status code above.",
    ],
    [("Routing, methods and status codes", 25), ("Authentication and authorisation (401 vs 403)", 20), ("Validation and uniform errors", 20),
     ("Pagination, search and allow-listed sorting", 20), ("Demonstration and code quality", 15)],
    ["Keep the token table in the constructor: token => ['user' => ..., 'role' => ...].",
     "Check authentication first, then authorisation, then existence, then validation."],
    C("Library API reference solution", r"""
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
""", r"""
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
""", "The demonstration covers 200, 201, 204, 400, 401, 403, 404, 405, 409 and 422. Authentication is checked before authorisation, authorisation before existence, and existence before validation, so each failure returns the most useful status."),
))

MODULE = MOD("REST APIs and HTTP Status Codes",
             "HTTP methods and status codes, resource-oriented design, a front controller and router, validation and uniform errors, pagination, bearer authentication, CORS and rate limiting.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="REST API design",
             concepts_desc="HTTP semantics, routing, JSON handlers and API security with runnable examples.")
