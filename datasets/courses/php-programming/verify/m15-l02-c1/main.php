<?php
declare(strict_types=1);

final class Router
{
    /** @var list<array{string,string,callable}> */
    private array $routes = [];

    public function add(string $method, string $pattern, callable $handler): void
    {
        $regex = '#^' . preg_replace('#\{(\w+)\}#', '(?P<$1>[^/]+)', $pattern) . '$#';
        $this->routes[] = [$method, $regex, $handler];
    }

    /** @return array{int, array} [status, body] */
    public function dispatch(string $method, string $path): array
    {
        $allowed = [];
        foreach ($this->routes as [$m, $regex, $handler]) {
            if (preg_match($regex, $path, $matches) === 1) {
                if ($m === $method) {
                    $params = array_filter($matches, 'is_string', ARRAY_FILTER_USE_KEY);
                    return [200, $handler($params)];
                }
                $allowed[] = $m;
            }
        }
        if ($allowed !== []) { return [405, ['error' => 'Method not allowed', 'allow' => implode(', ', $allowed)]]; }
        return [404, ['error' => 'Not found']];
    }
}

$r = new Router();
$r->add('GET', '/books', fn () => ['books' => ['Learning PHP', 'PHP Security']]);
$r->add('GET', '/books/{id}', fn (array $p) => ['id' => (int) $p['id']]);
$r->add('DELETE', '/books/{id}', fn (array $p) => ['deleted' => (int) $p['id']]);

foreach ([['GET', '/books'], ['GET', '/books/42'], ['POST', '/books/42'], ['GET', '/authors'], ['DELETE', '/books/7']] as [$m, $p]) {
    [$status, $body] = $r->dispatch($m, $p);
    echo str_pad("$m $p", 18), $status, ' ', json_encode($body), "\n";
}
