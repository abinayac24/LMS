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
