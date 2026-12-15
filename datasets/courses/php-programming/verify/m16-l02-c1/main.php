<?php
declare(strict_types=1);

$composer = json_decode(<<<'JSON'
{
    "name": "school/library-app",
    "require": { "php": "^8.3", "monolog/monolog": "^3.5" },
    "require-dev": { "phpunit/phpunit": "^11.0" },
    "autoload": { "psr-4": { "App\\": "src/", "App\\Legacy\\": "legacy/" } }
}
JSON, true, 512, JSON_THROW_ON_ERROR);

function locate(string $class, array $psr4): ?string
{
    $best = null;
    foreach ($psr4 as $prefix => $dir) {
        if (str_starts_with($class, $prefix) && ($best === null || strlen($prefix) > strlen($best[0]))) {
            $best = [$prefix, $dir];
        }
    }
    if ($best === null) {
        return null;
    }
    return $best[1] . str_replace('\\', '/', substr($class, strlen($best[0]))) . '.php';
}

foreach (['App\Http\HomeController', 'App\Legacy\OldReport', 'Monolog\Logger'] as $class) {
    echo str_pad($class, 26), ' => ', locate($class, $composer['autoload']['psr-4']) ?? '(another package / not mapped)', "\n";
}
echo 'runtime requirements: ', implode(', ', array_keys($composer['require'])), "\n";
echo 'dev tools: ', implode(', ', array_keys($composer['require-dev'])), "\n";
