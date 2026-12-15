<?php
declare(strict_types=1);

function psr4_path(string $class, array $map): ?string
{
    $bestPrefix = null;
    foreach ($map as $prefix => $dir) {
        if (str_starts_with($class, $prefix) && ($bestPrefix === null || strlen($prefix) > strlen($bestPrefix))) {
            $bestPrefix = $prefix;
        }
    }
    if ($bestPrefix === null) {
        return null;
    }
    return rtrim($map[$bestPrefix], '/') . '/' . str_replace('\\', '/', substr($class, strlen($bestPrefix))) . '.php';
}

$map = ['App\\' => 'src', 'App\\Legacy\\' => 'legacy/classes', 'Tests\\' => 'tests'];
foreach (['App\Model\Student', 'App\Http\Controller\LoginController', 'App\Util\Str', 'App\Legacy\Report', 'Tests\StrTest', 'Other\Thing'] as $c) {
    echo str_pad($c, 38), psr4_path($c, $map) ?? 'null', "\n";
}
