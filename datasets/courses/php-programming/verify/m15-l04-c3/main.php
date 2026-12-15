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
