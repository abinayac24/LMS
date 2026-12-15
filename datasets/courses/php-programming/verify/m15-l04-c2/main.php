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
