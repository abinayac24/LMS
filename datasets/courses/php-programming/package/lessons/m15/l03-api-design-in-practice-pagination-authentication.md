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

#### Example: Pagination with metadata and an allow-listed sort

```php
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
```

Expected output:

```text
{"data":["Alpha","Bravo"],"meta":{"total":5,"page":1,"per_page":2,"pages":3},"next":"\/books?page=2&per_page=2"}
{"data":["Echo"],"meta":{"total":5,"page":3,"per_page":2,"pages":3},"next":null}
{"data":["Charlie","Alpha","Bravo","Echo","Delta"],"meta":{"total":5,"page":1,"per_page":50,"pages":1},"next":null}
["Alpha","Bravo","Charlie"]
```

The page size is clamped between 1 and 50, an invalid sort field falls back to `title`, and every response says how many pages exist and where the next one is.

#### Example: Bearer token authentication with hashed tokens

```php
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
```

Expected output:

```text
401 Missing bearer token
200 OK for asha
403 Missing scope books:write
401 Token expired
401 Invalid token
```

Only the SHA-256 hash of each token is stored, so a stolen database does not reveal usable tokens. The result distinguishes 401 (not authenticated or expired) from 403 (authenticated but missing the scope).

#### Example: Rate limiting and CORS preflight

```php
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
```

Expected output:

```text
t=0 200 remaining=2
t=5 200 remaining=1
t=10 200 remaining=0
t=15 429 remaining=0 retry-after=45
t=59 429 remaining=0 retry-after=1
t=60 200 remaining=2
{"Access-Control-Allow-Origin":"https:\/\/app.example","Access-Control-Allow-Methods":"GET, POST, PUT, DELETE","Access-Control-Allow-Headers":"Authorization, Content-Type","Vary":"Origin"}
[]
```

A fixed window of 60 seconds allows 3 requests; the fourth and fifth requests within the window get 429 with the number of seconds until the window ends, and the counter restarts at second 60. Only an origin from the allow list receives CORS headers.

## Common mistakes

- Returning every record in one response.
- Using `Access-Control-Allow-Origin: *` together with cookies or credentials.
- Storing bearer tokens in clear text or comparing them with `==`.
- Putting tokens or secrets in query strings, which end up in logs.
- Changing the shape of an existing response without a new version.
- Treating CORS as a security feature for the server.
