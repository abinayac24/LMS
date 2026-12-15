<?php
declare(strict_types=1);

final class PageController
{
    public function home(): string { return 'home page'; }
    public function show(string $id): string { return "page $id"; }
}

final class Router
{
    private array $routes = [];

    public function add(string $method, string $pattern, array $handler): void
    {
        $this->routes[] = [$method, '#^' . preg_replace('#\{(\w+)\}#', '(?P<$1>[^/]+)', $pattern) . '$#', $handler];
    }

    public function dispatch(string $method, string $path): array
    {
        $allowed = [];
        foreach ($this->routes as [$m, $regex, $handler]) {
            if (preg_match($regex, $path, $found) === 1) {
                if ($m !== $method) { $allowed[] = $m; continue; }
                $args = array_values(array_filter($found, 'is_string', ARRAY_FILTER_USE_KEY));
                return [200, $handler[0]->{$handler[1]}(...$args)];
            }
        }
        return $allowed === [] ? [404, 'Not Found'] : [405, 'Method Not Allowed (allow: ' . implode(', ', $allowed) . ')'];
    }
}

$c = new PageController();
$r = new Router();
$r->add('GET', '/', [$c, 'home']);
$r->add('GET', '/pages/{id}', [$c, 'show']);

foreach ([['GET', '/'], ['GET', '/pages/about'], ['POST', '/pages/about'], ['GET', '/missing']] as [$m, $p]) {
    [$s, $body] = $r->dispatch($m, $p);
    echo "$m $p -> $s $body\n";
}
