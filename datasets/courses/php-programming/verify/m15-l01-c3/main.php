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
