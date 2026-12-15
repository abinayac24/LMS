<?php
declare(strict_types=1);

$search = 'cats & dogs/<3';
echo 'https://shop.example/search?' . http_build_query(['q' => $search, 'page' => 2]) . "\n";
echo 'segment: ' . rawurlencode($search) . "\n";

$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT;
$user = ['name' => '</script><script>alert(1)</script>', 'id' => 7];
echo '<script>const user = ' . json_encode($user, $flags) . ";</script>\n";
