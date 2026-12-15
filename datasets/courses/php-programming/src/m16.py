"""PHP-101 Module 16: Composer, namespaces, PSR-4 autoloading and MVC."""

from h import A, C, L, MOD, Q, links

L1 = L("Namespaces and Autoloading", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the name collisions that namespaces prevent,
- declare namespaces and import classes, functions and constants with `use`,
- distinguish unqualified, qualified and fully qualified names,
- write an autoloader with `spl_autoload_register` that maps class names to files,
- avoid the usual mistakes with leading backslashes and global functions.

## The problem namespaces solve

As programs grow and use third-party libraries, two authors will inevitably both write a class called `User`, `Logger` or `Router`. Without a way to separate them, PHP would refuse to run because a class cannot be declared twice. A **namespace** is a prefix that groups related classes, interfaces, functions and constants, so the full name of a class becomes `App\Models\User` instead of just `User`. Your application and a payment library can both have a `User` class as long as they live in different namespaces.

## Declaring and using namespaces

A file declares its namespace with the `namespace` statement, which must be the first statement after `declare(strict_types=1);`. Everything declared below it belongs to that namespace. The convention is one class per file, and a namespace that mirrors the folder structure.

A name can be written in three ways. An **unqualified** name (`User`) is resolved relative to the current namespace. A **qualified** name (`Models\User`) is resolved relative to the current namespace too. A **fully qualified** name begins with a backslash (`\App\Models\User`) and always means exactly that class. Use `use App\Models\User;` at the top of a file to import a class so you can write `User` in the body; add `as` to rename an import when two classes have the same short name (`use Lib\Logger as LibLogger;`). Classes in the global namespace, such as `DateTimeImmutable` or `InvalidArgumentException`, must be imported or written with a leading backslash when you are inside a namespace, because an unqualified name is looked up in the current namespace first. Functions and constants fall back to the global namespace automatically, which is why `strlen()` works everywhere, but importing with `use function` and `use const` is allowed and makes the dependency explicit.

## Autoloading

Without autoloading you must write `require` for every class file, in the right order. **Autoloading** lets PHP load a class file on demand: when code uses a class that is not yet defined, PHP calls the registered autoloader functions with the class name, and the function is expected to `require` the file. You register one with `spl_autoload_register(function (string $class): void { ... })`. A typical autoloader strips a namespace prefix, converts backslashes to directory separators, appends `.php` and includes the file if it exists. Because the file is only loaded when needed, start-up is fast and unused classes cost nothing.

## Why a standard matters

Every project could invent its own mapping, but then libraries could not be combined. The community standard **PSR-4** defines the mapping from a namespace prefix to a base directory, and Composer implements it for you. The next lessons use both.

## Good practice

- One class, interface, trait or enum per file, file name equal to the class name.
- Namespace equals directory path below the source root.
- Do not call `require` for classes; rely on the autoloader.
- Keep function and constant namespaces rare; classes carry most code.
""", code=[
    C("Namespaces, use and name resolution", r"""
<?php
declare(strict_types=1);

namespace Shop\Models {
    class User
    {
        public function __construct(public string $name) {}
    }
    const VERSION = '1.0';
    function helper(): string { return __FUNCTION__; }
}

namespace Library\Auth {
    class User
    {
        public function __construct(public string $login) {}
    }
}

namespace App {
    use Shop\Models\User;
    use Library\Auth\User as AuthUser;
    use function Shop\Models\helper;
    use const Shop\Models\VERSION;

    $a = new User('Asha');
    $b = new AuthUser('asha01');
    echo get_class($a), "\n";
    echo $b::class, "\n";
    echo User::class, ' ', \strlen('abc'), ' ', helper(), ' ', VERSION, "\n";
    echo \DateTimeImmutable::class, "\n";
    echo namespace\Report::class, "\n";
}
""", r"""
Shop\Models\User
Library\Auth\User
Shop\Models\User 3 Shop\Models\helper 1.0
DateTimeImmutable
App\Report
""", "Two classes named `User` coexist because their namespaces differ. `use ... as` gives the second one a different local name, `::class` returns the fully qualified name, and `namespace\\Report` means 'Report in the current namespace' (the class does not need to exist for `::class`)."),
    C("A hand-written PSR-4 style autoloader", r"""
<?php
declare(strict_types=1);

$root = sys_get_temp_dir() . '/php101_autoload_' . bin2hex(random_bytes(4));
mkdir("$root/src/Domain", 0777, true);

file_put_contents("$root/src/Domain/Money.php", <<<'PHP'
<?php
declare(strict_types=1);
namespace App\Domain;

final class Money
{
    public function __construct(public readonly int $cents) {}
    public function format(): string { return number_format($this->cents / 100, 2); }
}
PHP);

$loaded = [];
spl_autoload_register(function (string $class) use ($root, &$loaded): void {
    $prefix = 'App\\';
    if (!str_starts_with($class, $prefix)) {
        return;
    }
    $relative = substr($class, strlen($prefix));
    $file = $root . '/src/' . str_replace('\\', '/', $relative) . '.php';
    if (is_file($file)) {
        $loaded[] = $class;
        require $file;
    }
});

echo 'before use: ', class_exists('App\Domain\Money', false) ? 'loaded' : 'not loaded', "\n";
$m = new App\Domain\Money(123456);
echo 'after use: ', class_exists('App\Domain\Money', false) ? 'loaded' : 'not loaded', "\n";
echo $m->format(), "\n";
echo 'unknown class: ', class_exists('App\Domain\Missing') ? 'found' : 'not found', "\n";
echo 'autoloader calls: ', implode(', ', $loaded), "\n";

unlink("$root/src/Domain/Money.php");
rmdir("$root/src/Domain");
rmdir("$root/src");
rmdir($root);
""", r"""
before use: not loaded
after use: loaded
1,234.56
unknown class: not found
autoloader calls: App\Domain\Money
""", "The class file does not exist in memory until it is first used. The autoloader maps `App\\Domain\\Money` to `src/Domain/Money.php`. Looking up a class that has no file simply returns false and the autoloader is not forced to throw."),
], after=r"""
## Common mistakes

- Putting `namespace` after other code; it must come first (after `declare`).
- Forgetting to import global classes inside a namespace (`new DateTime()` is looked up as `App\DateTime`).
- Starting a `use` import with a leading backslash (not needed; it is always fully qualified).
- File paths that do not match the namespace, especially case on Linux servers (`user.php` is not `User.php`).
- Calling `require` for classes in addition to the autoloader.
""", links=links("namespaces", "autoload", "spl_autoload", "psr4"))

L2 = L("Composer: Dependencies, composer.json and PSR-4 Autoloading", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what Composer, Packagist and the `vendor` folder are,
- read and write a `composer.json` with `require`, `require-dev` and `autoload`,
- explain the difference between `composer.lock` and `composer.json`,
- install, update and remove packages, and dump the autoloader,
- configure PSR-4 autoloading for your own source folder.

## What Composer is

**Composer** is the dependency manager for PHP. You declare which libraries your project needs and Composer downloads them (with *their* dependencies) from **Packagist**, the main package repository, into a `vendor/` directory and generates one autoloader that loads all of it. Almost every modern PHP framework and library (Symfony, Laravel, PHPUnit, Monolog) is installed this way, so working with Composer is a core professional skill.

## composer.json

The file `composer.json` lives in the project root and describes the project. The important keys are:

```json
{
    "name": "school/library-app",
    "description": "Library catalogue",
    "type": "project",
    "require": {
        "php": "^8.3",
        "monolog/monolog": "^3.5"
    },
    "require-dev": {
        "phpunit/phpunit": "^11.0"
    },
    "autoload": {
        "psr-4": { "App\\": "src/" }
    },
    "autoload-dev": {
        "psr-4": { "Tests\\": "tests/" }
    },
    "config": { "sort-packages": true }
}
```

`require` lists packages needed to run the application, `require-dev` lists tools needed only during development (testing, static analysis), and `autoload` maps namespaces to folders. The backslash in `"App\\"` is doubled because the file is JSON.

## Version constraints

`^3.5` means "any version from 3.5.0 up to, but not including, 4.0.0" and follows **semantic versioning** (major.minor.patch: a major version may break compatibility, a minor adds features, a patch fixes bugs). `~3.5` allows 3.5 up to 4.0 in the same way for two components, `3.5.*` pins the minor version, and an exact `3.5.2` pins everything. The caret is the usual choice.

## Commands

| Command | Purpose |
|---|---|
| `composer init` | create a `composer.json` interactively |
| `composer require vendor/package` | add a dependency and install it |
| `composer require --dev vendor/package` | add a development dependency |
| `composer install` | install exactly what `composer.lock` records |
| `composer update` | find the newest allowed versions and rewrite the lock file |
| `composer remove vendor/package` | remove a dependency |
| `composer dump-autoload` | rebuild the autoloader after changing the `autoload` section |
| `composer audit` | report known vulnerabilities in installed packages |

## composer.lock and vendor

`composer.lock` records the exact versions that were installed. **Commit it** for applications so that every developer and the production server install identical versions with `composer install`. `composer update` is a deliberate action that changes versions. **Do not commit `vendor/`**; it can always be recreated, so add it to `.gitignore`. For production use `composer install --no-dev --optimize-autoloader`.

## Using the autoloader

Your entry point needs a single line: `require __DIR__ . '/vendor/autoload.php';`. After that you can use every package class and every class under your configured PSR-4 prefixes without any further `require`.

## PSR-4 in one paragraph

PSR-4 says: a namespace prefix maps to a base directory, and the rest of the class name maps to a relative path. With `"App\\": "src/"`, the class `App\Http\Controller\HomeController` lives in `src/Http/Controller/HomeController.php`. Class names equal file names and are case-sensitive.

## Security and hygiene

Packages are code that runs with your privileges. Prefer well-known maintained packages, review what you add, keep dependencies updated, run `composer audit` regularly and never put credentials into `composer.json`.
""", code=[
    C("Generating a PSR-4 class map from composer.json", r"""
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
""", r"""
App\Http\HomeController    => src/Http/HomeController.php
App\Legacy\OldReport       => legacy/OldReport.php
Monolog\Logger             => (another package / not mapped)
runtime requirements: php, monolog/monolog
dev tools: phpunit/phpunit
""", "This is what Composer's generated autoloader does: it picks the longest matching prefix, so `App\\Legacy\\OldReport` goes to `legacy/` rather than `src/Legacy/`. Classes outside your prefixes (Monolog) are mapped by the packages' own `composer.json` files."),
    C("Semantic versioning: does a version satisfy a caret constraint?", r"""
<?php
declare(strict_types=1);

function satisfies_caret(string $version, string $constraint): bool
{
    // ^X.Y.Z means >= X.Y.Z and < (X+1).0.0 (for X >= 1)
    $base = ltrim($constraint, '^');
    [$major] = explode('.', $base);
    return version_compare($version, $base, '>=') && version_compare($version, ($major + 1) . '.0.0', '<');
}

foreach (['3.5.0', '3.9.1', '4.0.0', '3.4.9', '2.0.0'] as $v) {
    printf("%-6s satisfies ^3.5: %s\n", $v, satisfies_caret($v, '^3.5') ? 'yes' : 'no');
}
echo version_compare(PHP_VERSION, '8.3.0', '>=') ? "PHP 8.3 or newer\n" : "older PHP\n";
""", r"""
3.5.0  satisfies ^3.5: yes
3.9.1  satisfies ^3.5: yes
4.0.0  satisfies ^3.5: no
3.4.9  satisfies ^3.5: no
2.0.0  satisfies ^3.5: no
PHP 8.3 or newer
""", "`version_compare()` is the built-in way to compare version strings. A caret constraint accepts new minor and patch versions but never the next major version, which may break compatibility."),
], after=r"""
## Common mistakes

- Editing files inside `vendor/`; changes are lost on the next install.
- Committing `vendor/` but not `composer.lock` (the reverse is correct).
- Forgetting `composer dump-autoload` after adding a new PSR-4 prefix.
- Running `composer update` on the production server instead of `composer install`.
- Single backslash in the JSON `autoload` section.
- Class file names that do not match the class names exactly.
""", links=links("composer_intro", "composer_basic", "psr4", "traversy_beginners"))

L3 = L("MVC: Models, Views, Controllers and a Front Controller", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the responsibilities of the model, the view and the controller,
- structure a PHP project with a public folder, source folder and templates,
- build a small router-controller-view flow with escaping in the view,
- explain dependency injection and why controllers receive their dependencies,
- recognise when logic is in the wrong layer.

## Why separate responsibilities

A page that mixes SQL queries, business rules and HTML in one file is hard to test, hard to reuse and easy to break. The **Model-View-Controller** pattern splits the application into three roles so each can change independently:

- The **model** contains the data and the business rules: entities, validation, repositories that talk to the database. It knows nothing about HTTP or HTML.
- The **view** turns data into output: an HTML template, or JSON for an API. It contains presentation logic only (loops, conditionals, escaping), never queries.
- The **controller** is the glue: it receives the request, asks the model for data or tells it to change, and chooses the view and the response (including redirects and status codes). Controllers stay thin.

## A typical project layout

```
project/
├── composer.json
├── public/            only this folder is web-accessible
│   └── index.php      the front controller
├── src/
│   ├── Controller/
│   ├── Model/
│   └── Http/          Request, Response, Router
├── templates/         views
├── config/
├── storage/           database file, logs (not public)
├── tests/
└── vendor/
```

Keeping code outside `public/` means that a server misconfiguration cannot expose your source or configuration as plain text.

## The request flow

1. The web server sends every request to `public/index.php`.
2. The front controller loads the autoloader, builds a `Request` and calls the router.
3. The router chooses a controller method from the URL and HTTP method.
4. The controller uses model classes (for example `BookRepository`) to read or write data.
5. The controller renders a template with the data, or builds a JSON response.
6. The response (status, headers, body) is sent to the client.

## Views and escaping

Templates are the place where cross-site scripting happens. A helper such as `e()` that calls `htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')` should be used for every dynamic value. Template engines such as Twig and Blade escape by default, which is the main reason to use them in larger projects.

## Dependency injection

A controller should not create its own database connection or repository with `new` inside methods. Instead, the objects it needs are passed to its constructor (**dependency injection**). The front controller, or a small container, builds the objects once and wires them together. This makes it possible to test a controller with an in-memory repository and to swap the implementation without editing the controller. Depend on an interface (`BookRepository`) rather than a concrete class when there is more than one implementation.

## When to use a framework

The example in this lesson is deliberately small so you see every moving part. In production projects, Symfony, Laravel or Slim provide routing, dependency injection, templates, validation, security and testing support, and are better maintained than a home-grown framework. The concepts you learn here are exactly what these frameworks implement.

## Signs of a design problem

SQL in a template, HTML in a model, `$_POST` read inside a model, a controller with hundreds of lines, or business rules (discount calculation) inside a controller are all signs that code sits in the wrong layer.
""", code=[
    C("A small MVC application with injected dependencies", r"""
<?php
declare(strict_types=1);

namespace App\Model {
    final class Book
    {
        public function __construct(public readonly int $id, public readonly string $title, public readonly string $author) {}
    }

    interface BookRepository
    {
        /** @return list<Book> */
        public function all(): array;
        public function find(int $id): ?Book;
    }

    final class InMemoryBookRepository implements BookRepository
    {
        /** @var array<int, Book> */
        private array $books;

        public function __construct()
        {
            $this->books = [
                1 => new Book(1, 'Learning PHP', 'A. Rao'),
                2 => new Book(2, 'Tom & Jerry <Guide>', 'S. Mehta'),
            ];
        }

        public function all(): array { return array_values($this->books); }
        public function find(int $id): ?Book { return $this->books[$id] ?? null; }
    }
}

namespace App\View {
    function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

    final class View
    {
        public function render(string $template, array $data): string
        {
            return match ($template) {
                'list' => "<ul>\n" . implode("\n", array_map(fn ($b) => '  <li><a href="/books/' . $b->id . '">' . e($b->title) . '</a> by ' . e($b->author) . '</li>', $data['books'])) . "\n</ul>",
                'show' => '<h1>' . e($data['book']->title) . '</h1><p>' . e($data['book']->author) . '</p>',
                'not_found' => '<h1>Not found</h1>',
            };
        }
    }
}

namespace App\Controller {
    use App\Model\BookRepository;
    use App\View\View;

    final class BookController
    {
        public function __construct(private BookRepository $books, private View $view) {}

        /** @return array{int, string} */
        public function index(): array
        {
            return [200, $this->view->render('list', ['books' => $this->books->all()])];
        }

        public function show(int $id): array
        {
            $book = $this->books->find($id);
            return $book === null
                ? [404, $this->view->render('not_found', [])]
                : [200, $this->view->render('show', ['book' => $book])];
        }
    }
}

namespace {
    use App\Controller\BookController;
    use App\Model\InMemoryBookRepository;
    use App\View\View;

    $controller = new BookController(new InMemoryBookRepository(), new View());

    function route(BookController $c, string $path): array
    {
        if ($path === '/books') { return $c->index(); }
        if (preg_match('#^/books/(\d+)$#', $path, $m) === 1) { return $c->show((int) $m[1]); }
        return [404, '<h1>Not found</h1>'];
    }

    foreach (['/books', '/books/2', '/books/9', '/nowhere'] as $path) {
        [$status, $html] = route($controller, $path);
        echo "$path -> $status\n$html\n\n";
    }
}
""", r"""
/books -> 200
<ul>
  <li><a href="/books/1">Learning PHP</a> by A. Rao</li>
  <li><a href="/books/2">Tom &amp; Jerry &lt;Guide&gt;</a> by S. Mehta</li>
</ul>

/books/2 -> 200
<h1>Tom &amp; Jerry &lt;Guide&gt;</h1><p>S. Mehta</p>

/books/9 -> 404
<h1>Not found</h1>

/nowhere -> 404
<h1>Not found</h1>
""", "The controller receives a repository and a view through its constructor and returns a status and body. The title `Tom & Jerry <Guide>` is escaped by the view (`&amp;`, `&lt;`), so a user-controlled title cannot inject markup."),
], after=r"""
## Common mistakes

- Putting business rules in controllers or templates.
- Creating dependencies with `new` inside controller methods, which makes testing hard.
- Echoing user data in templates without escaping.
- Exposing the project root instead of `public/` as the web root.
- Building a large home-grown framework instead of using a maintained one.
""", links=links("oop", "namespaces", "owasp_xss", "traversy_oop"))

practice = L("Practice: Namespaces, Composer and MVC Exercises", 55, r"""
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
""", code=[
    C("B1 and I1 solution", r"""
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
""", r"""
App\Model\Student                     src/Model/Student.php
App\Http\Controller\LoginController   src/Http/Controller/LoginController.php
App\Util\Str                          src/Util/Str.php
App\Legacy\Report                     legacy/classes/Report.php
Tests\StrTest                         tests/StrTest.php
Other\Thing                           null
""", "Longest-prefix matching sends `App\\Legacy\\Report` to the legacy directory. Names outside every prefix return `null`."),
    C("B2 solution: composer.json round trip", r"""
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
""", r"""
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
""", "`json_encode` doubles the backslash of the namespace prefix for you. `JSON_UNESCAPED_SLASHES` keeps `src/` readable."),
    C("I2 solution: injecting the repository", r"""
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
""", r"""
200 Asha &lt;b&gt;
404 Not Found
200 Test Student
""", "The same controller works with the real database repository and with a fake one for tests, because it depends only on the interface."),
    C("A1 solution: router with 404 and 405 connected to controllers", r"""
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
""", r"""
GET / -> 200 home page
GET /pages/about -> 200 page about
POST /pages/about -> 405 Method Not Allowed (allow: GET)
GET /missing -> 404 Not Found
""", "Named captures become the arguments of the controller method. The router never needs to know what the controllers do."),
])

quiz = L("Quiz: Namespaces, Composer and MVC", 20, r"""
## Learning objectives

- Check your understanding of namespaces, Composer, autoloading and the MVC pattern.
- Explain why each convention exists.
""", quiz=[
    Q("mcq", "With the mapping `\"App\\\\\": \"src/\"`, where does PSR-4 expect the class `App\\Http\\HomeController`?", 1,
      "The prefix `App\\` is replaced by `src/`, the remaining path is `Http/HomeController.php`.",
      options=["app/http/homecontroller.php", "src/Http/HomeController.php", "src/App/Http/HomeController.php", "vendor/App/Http/HomeController.php"]),
    Q("truefalse", "You should commit the `vendor/` directory but not `composer.lock`.", False,
      "Commit `composer.lock` (reproducible installs) and ignore `vendor/`, which can be recreated."),
    Q("mcq", "Which command installs exactly the versions recorded in `composer.lock`?", 0,
      "`composer install` honours the lock file; `composer update` changes it.",
      options=["composer install", "composer update", "composer init", "composer dump-autoload"]),
    Q("fill", "In a namespaced file, the global class `DateTimeImmutable` must be imported with `use` or written as ___DateTimeImmutable.", "\\",
      "A leading backslash means fully qualified, so PHP does not look in the current namespace."),
    Q("short", "What does the caret in the constraint `^3.5` allow?", "Versions from 3.5.0 up to but not including 4.0.0.",
      "Composer follows semantic versioning: new minor and patch versions are accepted, a new major version is not."),
    Q("multi", "Which tasks belong in the controller of an MVC application?", [0, 2],
      "The controller reads the request, calls the model and chooses the response. SQL belongs to the model/repository, HTML to the view.",
      options=["Read request parameters and choose the response", "Write SQL queries", "Call the model and pick a view", "Format HTML markup"]),
    Q("debug", "The autoloader works on Windows but fails on Linux for `App\\Models\\User` stored in `src/models/User.php`. What is wrong?", "The folder name is `models` but the namespace is `Models`; Linux paths are case-sensitive.",
      "Rename the directory so path and namespace match exactly."),
    Q("truefalse", "Dependency injection means a class receives the objects it needs instead of creating them itself.", True,
      "This makes classes easier to test and to change."),
    Q("short", "Why should only the `public/` directory be the web server's document root?", "So configuration, source code and storage files cannot be requested directly from the web.",
      "Even a misconfigured PHP handler then cannot expose secrets."),
])

assignment = L("Assignment: Restructure a Script into a Composer MVC Project", 75, r"""
## Learning objectives

- Design a small project with Composer-style autoloading and an MVC structure.
- Demonstrate the pieces working together, including escaping and error responses.

## Context

A teacher has one long script that lists courses, shows a single course and creates enrolments. You will restructure it into a small PSR-4 project. Because everything must run as a single file in this course, the namespaces are declared with braces in one file, but the namespace layout is exactly what you would put into separate files under `src/`.
""", assignment=A(
    "Course catalogue in MVC structure",
    r"""
Produce the namespaces, classes and a demonstration run for a course catalogue (list, show, enrol) with MVC separation and a written `composer.json`.
""",
    [
        "Namespaces `Catalogue\\Model`, `Catalogue\\Controller` and `Catalogue\\View`; give the file path of every class under `src/` as a comment.",
        "A `CourseRepository` interface with an in-memory implementation; a `Course` model with `id`, `title`, `seats` and a method `enrol()` that refuses when no seats remain (throw a domain exception).",
        "`CourseController` with `index()`, `show(int $id)` and `enrol(int $id)` returning `[status, body]`; unknown course 404, full course 409.",
        "A `View` that escapes every dynamic value with `htmlspecialchars`.",
        "A router function dispatching four or more requests, including one 404 and one 409.",
        "A `composer.json` (as a JSON string printed with `json_encode`) with the PSR-4 mapping.",
    ],
    [("Correct namespaces and PSR-4 paths", 20), ("MVC separation and dependency injection", 25), ("Business rules and error handling", 20), ("Escaping in the view", 15), ("Demonstration and composer.json", 20)],
    ["The model throws; the controller catches and converts to a status code.", "Escape titles in the view, not in the model."],
    C("Course catalogue reference solution", r"""
<?php
declare(strict_types=1);

namespace Catalogue\Model {          // src/Model/
    final class CourseFull extends \DomainException {}   // src/Model/CourseFull.php

    final class Course                                    // src/Model/Course.php
    {
        public function __construct(public readonly int $id, public readonly string $title, private int $seats) {}
        public function seats(): int { return $this->seats; }
        public function enrol(): void
        {
            if ($this->seats === 0) { throw new CourseFull("{$this->title} is full"); }
            $this->seats--;
        }
    }

    interface CourseRepository                            // src/Model/CourseRepository.php
    {
        public function find(int $id): ?Course;
        /** @return list<Course> */
        public function all(): array;
    }

    final class InMemoryCourseRepository implements CourseRepository   // src/Model/InMemoryCourseRepository.php
    {
        private array $items;
        public function __construct() { $this->items = [1 => new Course(1, 'PHP & Web', 2), 2 => new Course(2, 'SQL <Basics>', 0)]; }
        public function find(int $id): ?Course { return $this->items[$id] ?? null; }
        public function all(): array { return array_values($this->items); }
    }
}

namespace Catalogue\View {            // src/View/View.php
    final class View
    {
        private static function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

        public function list(array $courses): string
        {
            return '<ul>' . implode('', array_map(fn ($c) => '<li>' . self::e($c->title) . ' (' . $c->seats() . ' seats)</li>', $courses)) . '</ul>';
        }
        public function show(\Catalogue\Model\Course $c): string { return '<h1>' . self::e($c->title) . '</h1>'; }
        public function message(string $m): string { return '<p>' . self::e($m) . '</p>'; }
    }
}

namespace Catalogue\Controller {      // src/Controller/CourseController.php
    use Catalogue\Model\{CourseFull, CourseRepository};
    use Catalogue\View\View;

    final class CourseController
    {
        public function __construct(private CourseRepository $courses, private View $view) {}

        public function index(): array { return [200, $this->view->list($this->courses->all())]; }

        public function show(int $id): array
        {
            $c = $this->courses->find($id);
            return $c === null ? [404, $this->view->message('Course not found')] : [200, $this->view->show($c)];
        }

        public function enrol(int $id): array
        {
            $c = $this->courses->find($id);
            if ($c === null) { return [404, $this->view->message('Course not found')]; }
            try {
                $c->enrol();
                return [200, $this->view->message("Enrolled in {$c->title}")];
            } catch (CourseFull $e) {
                return [409, $this->view->message($e->getMessage())];
            }
        }
    }
}

namespace {
    use Catalogue\Controller\CourseController;
    use Catalogue\Model\InMemoryCourseRepository;
    use Catalogue\View\View;

    $app = new CourseController(new InMemoryCourseRepository(), new View());

    function route(CourseController $c, string $method, string $path): array
    {
        if ($method === 'GET' && $path === '/courses') { return $c->index(); }
        if (preg_match('#^/courses/(\d+)(/enrol)?$#', $path, $m) === 1) {
            if ($method === 'GET' && !isset($m[2])) { return $c->show((int) $m[1]); }
            if ($method === 'POST' && isset($m[2])) { return $c->enrol((int) $m[1]); }
        }
        return [404, '<p>No such route</p>'];
    }

    foreach ([['GET', '/courses'], ['GET', '/courses/1'], ['POST', '/courses/1/enrol'], ['POST', '/courses/1/enrol'],
              ['POST', '/courses/1/enrol'], ['POST', '/courses/2/enrol'], ['GET', '/courses/9'], ['GET', '/nowhere']] as [$m, $p]) {
        [$s, $html] = route($app, $m, $p);
        echo str_pad("$m $p", 24), "$s $html\n";
    }

    echo json_encode(['name' => 'school/catalogue', 'require' => ['php' => '^8.3'], 'autoload' => ['psr-4' => ['Catalogue\\' => 'src/']]], JSON_UNESCAPED_SLASHES), "\n";
}
""", r"""
GET /courses            200 <ul><li>PHP &amp; Web (2 seats)</li><li>SQL &lt;Basics&gt; (0 seats)</li></ul>
GET /courses/1          200 <h1>PHP &amp; Web</h1>
POST /courses/1/enrol   200 <p>Enrolled in PHP &amp; Web</p>
POST /courses/1/enrol   200 <p>Enrolled in PHP &amp; Web</p>
POST /courses/1/enrol   409 <p>PHP &amp; Web is full</p>
POST /courses/2/enrol   409 <p>SQL &lt;Basics&gt; is full</p>
GET /courses/9          404 <p>Course not found</p>
GET /nowhere            404 <p>No such route</p>
{"name":"school/catalogue","require":{"php":"^8.3"},"autoload":{"psr-4":{"Catalogue\\":"src/"}}}
""", "Seats go from 2 to 0 after two enrolments, so the third attempt returns 409. Course 2 starts with 0 seats. The titles `PHP & Web` and `SQL <Basics>` are escaped in the HTML, and the `composer.json` shows the PSR-4 prefix as `Catalogue\\\\` (escaped for JSON)."),
))

MODULE = MOD("Composer, Namespaces, PSR-4 and MVC",
             "Namespaces and autoloading, Composer and composer.json, PSR-4 mapping, and structuring a project with models, views, controllers and dependency injection.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Project structure with Composer and MVC",
             concepts_desc="Namespaces, autoloading, Composer and a small MVC application you can run.")
