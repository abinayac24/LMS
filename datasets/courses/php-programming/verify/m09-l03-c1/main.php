<?php
declare(strict_types=1);

$product = ['id' => 7, 'name' => 'Café mug', 'price' => 12.0, 'tags' => ['kitchen', 'gift'], 'dims' => null, 'meta' => []];
echo json_encode($product), "\n";
echo json_encode($product, JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION), "\n";
echo json_encode(['a' => 1, 'b' => [1, 2]], JSON_PRETTY_PRINT), "\n";

$json = '{"id": 7, "name": "Mug", "tags": ["a", "b"], "size": {"w": 8.5, "h": 10}}';
$data = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
echo $data['name'], ' ', $data['tags'][1], ' ', $data['size']['w'], "\n";
var_dump($data['size']['h']);
