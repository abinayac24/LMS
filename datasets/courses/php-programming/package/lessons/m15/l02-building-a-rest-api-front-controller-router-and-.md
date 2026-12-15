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

#### Example: A small router with parameters and 404/405

```php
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
```

Expected output:

```text
GET /books        200 {"books":["Learning PHP","PHP Security"]}
GET /books/42     200 {"id":42}
POST /books/42    405 {"error":"Method not allowed","allow":"GET, DELETE"}
GET /authors      404 {"error":"Not found"}
DELETE /books/7   200 {"deleted":7}
```

`{id}` becomes a named capture group. A known path with the wrong method answers 405 and lists the allowed methods, an unknown path answers 404.

#### Example: A complete in-memory books API

```php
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
```

Expected output:

```text
POST /books     201 {"data":{"id":1,"title":"Learning PHP","price":3000}}
POST /books     422 {"error":{"code":"validation_failed","message":"Validation failed","details":{"title":"required, at most 100 characters","price":"must be a non-negative integer (cents)"}}}
POST /books     400 {"error":{"code":"invalid_json","message":"Body is not valid JSON"}}
GET /books/1    200 {"data":{"id":1,"title":"Learning PHP","price":3000}}
PUT /books/1    200 {"data":{"id":1,"title":"Learning PHP 8","price":3500}}
GET /books      200 {"data":[{"id":1,"title":"Learning PHP 8","price":3500}]}
DELETE /books/1 204 (no body)
GET /books/1    404 {"error":{"code":"not_found","message":"Book 1 not found"}}
PATCH /books    404 {"error":{"code":"not_found","message":"No such route"}}
```

One method takes the request and returns `[status, body]`. Success paths return 200, 201 or 204; the `catch` blocks map domain exceptions to 404, 422 and 400 in a single place, and every error uses the same JSON shape.

#### Example: Running the API over HTTP (instructions)

```php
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
```

## Common mistakes

- Letting PHP warnings or HTML error pages leak into a JSON response (turn `display_errors` off).
- Reading the body from `$_POST` instead of `php://input`.
- Putting all logic in the front controller; keep it to translating HTTP to calls and back.
- Returning different error formats from different handlers.
- Returning stack traces or SQL errors to clients.
- Forgetting `Content-Type: application/json` on the response.
