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

#### Example: Generating a PSR-4 class map from composer.json

```php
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
```

Expected output:

```text
App\Http\HomeController    => src/Http/HomeController.php
App\Legacy\OldReport       => legacy/OldReport.php
Monolog\Logger             => (another package / not mapped)
runtime requirements: php, monolog/monolog
dev tools: phpunit/phpunit
```

This is what Composer's generated autoloader does: it picks the longest matching prefix, so `App\Legacy\OldReport` goes to `legacy/` rather than `src/Legacy/`. Classes outside your prefixes (Monolog) are mapped by the packages' own `composer.json` files.

#### Example: Semantic versioning: does a version satisfy a caret constraint?

```php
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
```

Expected output:

```text
3.5.0  satisfies ^3.5: yes
3.9.1  satisfies ^3.5: yes
4.0.0  satisfies ^3.5: no
3.4.9  satisfies ^3.5: no
2.0.0  satisfies ^3.5: no
PHP 8.3 or newer
```

`version_compare()` is the built-in way to compare version strings. A caret constraint accepts new minor and patch versions but never the next major version, which may break compatibility.

## Common mistakes

- Editing files inside `vendor/`; changes are lost on the next install.
- Committing `vendor/` but not `composer.lock` (the reverse is correct).
- Forgetting `composer dump-autoload` after adding a new PSR-4 prefix.
- Running `composer update` on the production server instead of `composer install`.
- Single backslash in the JSON `autoload` section.
- Class file names that do not match the class names exactly.
