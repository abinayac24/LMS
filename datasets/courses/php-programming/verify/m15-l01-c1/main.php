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
