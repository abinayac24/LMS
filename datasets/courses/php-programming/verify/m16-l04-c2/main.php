<?php
declare(strict_types=1);

$composer = [
    'name' => 'school/gradebook',
    'type' => 'project',
    'require' => ['php' => '^8.3', 'monolog/monolog' => '^3.5'],
    'require-dev' => ['phpunit/phpunit' => '^11.0'],
    'autoload' => ['psr-4' => ['Gradebook\\' => 'src/']],
];
$json = json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
echo $json, "\n";
$back = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
echo $back === $composer ? "round trip OK\n" : "mismatch\n";
