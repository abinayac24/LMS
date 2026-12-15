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
