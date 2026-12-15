## Learning objectives

By the end of this lesson you will be able to:

- read and write whole files with `file_get_contents` and `file_put_contents`,
- process large files line by line with `fopen`, `fgets` and `fclose`,
- append safely, lock files and clean up temporary files,
- prevent directory traversal when a path comes from user input.

## Whole-file functions

For small files the one-line functions are the clearest tools. `file_put_contents($path, $data)` creates or overwrites a file and returns the number of bytes written (or `false` on failure); with the flag `FILE_APPEND` it adds to the end, and `LOCK_EX` asks the operating system for an exclusive lock so two requests do not interleave their writes. `file_get_contents($path)` returns the whole content as a string, and `file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES)` returns an array of lines. Always check for `false`: a missing file or a permission problem does not throw by default, it returns `false` and emits a warning.

## Streams with fopen

Reading a 2 GB log with `file_get_contents` would need 2 GB of memory. A **stream** processes the file piece by piece: `fopen($path, 'r')` returns a handle, `fgets($handle)` reads one line, `feof($handle)` tells whether the end was reached and `fclose($handle)` releases the handle. The mode string selects the behaviour: `r` read, `w` write (truncates), `a` append, `x` create and fail if the file exists, and `+` for read and write. Because PHP releases handles at the end of the script, forgetting `fclose` is rarely fatal, but closing explicitly keeps long-running scripts healthy.

## Paths and the file system

Use `__DIR__` for paths relative to the current script instead of relying on the working directory, `DIRECTORY_SEPARATOR` (or forward slashes, which work on Windows too) and `sys_get_temp_dir()` for scratch space. Useful helpers are `is_file`, `is_dir`, `file_exists`, `filesize`, `mkdir($dir, 0775, true)`, `unlink`, `rename`, `glob` and `pathinfo`. `tempnam()` creates a uniquely named temporary file that no other process can accidentally reuse.

## Directory traversal

If a path is built from user input (`"uploads/" . $_GET['file']`), a value such as `../../etc/passwd` escapes the intended folder. Defend with an allow list of names, or resolve the path with `realpath()` and check that the result still starts with the permitted base directory. Never trust file names supplied by a client, including the names of uploaded files, and keep uploads outside the web root or serve them through a script that checks permissions.

#### Example: Write, append and read a text file

```php
<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'php101');
$written = file_put_contents($path, "first line\nsecond line\n", LOCK_EX);
file_put_contents($path, "third line\n", FILE_APPEND | LOCK_EX);

echo "bytes written first: $written\n";
echo 'size now: ', filesize($path), " bytes\n";
echo file_get_contents($path);

$lines = file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
echo count($lines), ' lines; last = ', end($lines), "\n";

var_dump(@file_get_contents($path . '.missing'));
unlink($path);
var_dump(file_exists($path));
```

Expected output:

```text
bytes written first: 23
size now: 34 bytes
first line
second line
third line
3 lines; last = third line
bool(false)
bool(false)
```

`LOCK_EX` guards against concurrent writers. The `@` suppresses the warning for the deliberate missing file so the example shows the `false` result; in real code check the return value instead of silencing errors.

#### Example: Streaming a file line by line

```php
<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'log');
file_put_contents($path, "INFO start\nERROR disk full\nINFO retry\nERROR timeout\nINFO done\n");

$handle = fopen($path, 'r');
if ($handle === false) {
    exit("cannot open\n");
}
$errors = 0;
$lineNo = 0;
while (($line = fgets($handle)) !== false) {
    $lineNo++;
    if (str_starts_with($line, 'ERROR')) {
        $errors++;
        echo "line $lineNo: ", rtrim($line), "\n";
    }
}
fclose($handle);
unlink($path);
echo "$errors error lines out of $lineNo\n";
```

Expected output:

```text
line 2: ERROR disk full
line 4: ERROR timeout
2 error lines out of 5
```

Only one line is held in memory at a time, so the same code works for a file of any size. `fgets` returns `false` at the end of the file; compare with `!== false` so an empty last line is not mistaken for the end.

#### Example: Blocking directory traversal with realpath

```php
<?php
declare(strict_types=1);

function safe_path(string $baseDir, string $userFile): ?string
{
    $base = realpath($baseDir);
    $full = realpath($baseDir . DIRECTORY_SEPARATOR . $userFile);
    if ($base === false || $full === false) { return null; }
    return str_starts_with($full, $base . DIRECTORY_SEPARATOR) ? $full : null;
}

$base = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'safe_demo';
mkdir($base, 0775, true);
file_put_contents($base . '/report.txt', 'ok');

var_dump(safe_path($base, 'report.txt') !== null);
var_dump(safe_path($base, '../' . basename($base) . '/report.txt') !== null);   // resolves back inside
var_dump(safe_path($base, '../../../etc/passwd'));
var_dump(safe_path($base, 'missing.txt'));

unlink($base . '/report.txt');
rmdir($base);
```

Expected output:

```text
bool(true)
bool(true)
NULL
NULL
```

`realpath` resolves `..` segments and symbolic links and returns `false` for names that do not exist. The prefix check then proves that the result is still inside the allowed folder. A path that escapes, or does not exist, returns `null`.

## Common mistakes

- Not checking for `false` after `fopen`, `file_get_contents` or `file_put_contents`.
- Reading a huge file into memory with `file()` or `file_get_contents`.
- Using `w` mode when `a` was intended and erasing the file.
- Building paths from user input without checking the result.
- Relying on the current working directory instead of `__DIR__`.
- Forgetting file locking when several requests write the same file.
