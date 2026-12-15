## Learning objectives

- Apply namespaces, PSR-4 mapping and the MVC separation to realistic exercises.
- Debug common autoloading and structure problems.

## Beginner

**B1.** Write the fully qualified class name and the file path (PSR-4 prefix `App\` mapped to `src/`) for each class: `App\Model\Student`, `App\Http\Controller\LoginController`, `App\Util\Str`.

**B2.** Write a `composer.json` for a project named `school/gradebook` that requires PHP 8.3 and `monolog/monolog` `^3.5`, has `phpunit/phpunit` as a dev dependency and maps `Gradebook\` to `src/`.

## Intermediate

**I1.** Write a `psr4_path(string $class, array $map): ?string` function that supports several prefixes and prefers the longest match.

**I2.** Refactor a controller that calls `new PDO(...)` inside a method so that the repository is injected through the constructor.

## Advanced

**A1.** Write a router that supports `{id}` parameters and returns 404 for unknown paths and 405 for known paths with the wrong method, then connects it to two controller methods.

## Debugging exercise

A class `App\Models\User` is stored at `src/models/User.php` and the autoloader cannot find it on the Linux production server although it works on the Windows laptop. **Why?** PSR-4 paths are case-sensitive on Linux: the namespace `Models` requires the folder `Models`, not `models`. Windows ignores case, so the error only appears in production. Rename the folder and keep the namespace and path identical.

## Real-world scenario: moving a script to a structure

A single `index.php` file reads `$_GET['id']`, runs SQL and prints HTML. Describe the files you would create (front controller, controller, repository, template) and which code moves into each.

#### Example: B1 and I1 solution

```php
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
```

Expected output:

```text
App\Model\Student                     src/Model/Student.php
App\Http\Controller\LoginController   src/Http/Controller/LoginController.php
App\Util\Str                          src/Util/Str.php
App\Legacy\Report                     legacy/classes/Report.php
Tests\StrTest                         tests/StrTest.php
Other\Thing                           null
```

Longest-prefix matching sends `App\Legacy\Report` to the legacy directory. Names outside every prefix return `null`.

#### Example: B2 solution: composer.json round trip

```php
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
```

Expected output:

```text
{
    "name": "school/gradebook",
    "type": "project",
    "require": {
        "php": "^8.3",
        "monolog/monolog": "^3.5"
    },
    "require-dev": {
        "phpunit/phpunit": "^11.0"
    },
    "autoload": {
        "psr-4": {
            "Gradebook\\": "src/"
        }
    }
}
round trip OK
```

`json_encode` doubles the backslash of the namespace prefix for you. `JSON_UNESCAPED_SLASHES` keeps `src/` readable.

#### Example: I2 solution: injecting the repository

```php
<?php
declare(strict_types=1);

interface StudentRepository
{
    public function find(int $id): ?array;
}

final class PdoStudentRepository implements StudentRepository
{
    public function __construct(private PDO $pdo) {}

    public function find(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, name FROM students WHERE id = :id');
        $stmt->execute(['id' => $id]);
        return $stmt->fetch(PDO::FETCH_ASSOC) ?: null;
    }
}

final class FakeStudentRepository implements StudentRepository
{
    public function find(int $id): ?array { return $id === 1 ? ['id' => 1, 'name' => 'Test Student'] : null; }
}

final class StudentController
{
    public function __construct(private StudentRepository $students) {}

    public function show(int $id): string
    {
        $s = $this->students->find($id);
        return $s === null ? '404 Not Found' : '200 ' . htmlspecialchars($s['name'], ENT_QUOTES, 'UTF-8');
    }
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT)');
$pdo->exec("INSERT INTO students VALUES (1, 'Asha <b>')");

echo (new StudentController(new PdoStudentRepository($pdo)))->show(1), "\n";
echo (new StudentController(new PdoStudentRepository($pdo)))->show(5), "\n";
echo (new StudentController(new FakeStudentRepository()))->show(1), "\n";
```

Expected output:

```text
200 Asha &lt;b&gt;
404 Not Found
200 Test Student
```

The same controller works with the real database repository and with a fake one for tests, because it depends only on the interface.

#### Example: A1 solution: router with 404 and 405 connected to controllers

```php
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
```

Expected output:

```text
GET / -> 200 home page
GET /pages/about -> 200 page about
POST /pages/about -> 405 Method Not Allowed (allow: GET)
GET /missing -> 404 Not Found
```

Named captures become the arguments of the controller method. The router never needs to know what the controllers do.
