## Learning objectives

By the end of this lesson you will be able to:

- explain the purpose of automated tests and write them with PHPUnit conventions,
- use static analysis and coding standards to find problems early,
- prepare for the final assessment with a plan covering the course topics,
- choose next steps in the PHP ecosystem.

## Why test

Tests are executable specifications. They tell you whether a change broke something within seconds, they document the intended behaviour, and they make refactoring safe. For the security topics of this module they are especially valuable: a test that tries an injection string, a foreign record id or a request without a CSRF token proves the control still works after the next change. In the capstone you wrote a tiny test harness; real projects use **PHPUnit**, which provides test classes, assertions, data providers, mocks and reports.

## PHPUnit in brief

A test is a class in the `Tests` namespace extending `PHPUnit\Framework\TestCase`; each public method whose name starts with `test` (or that carries the `#[Test]` attribute) is a test. Inside it you arrange the objects, act on them and call assertions such as `assertSame`, `assertTrue`, `assertCount` and `expectException`. A **data provider** supplies several input and expected-output pairs to one test method. Install PHPUnit as a dev dependency (`composer require --dev phpunit/phpunit`) and run it with `vendor/bin/phpunit`. Because PHPUnit needs Composer packages that are not part of this course environment, the examples in this course use a minimal harness with the same arrange-act-assert structure; the move to PHPUnit is mostly a change of syntax.

## What to test

Test behaviour at the boundaries of your rules: valid and invalid input, the smallest and largest allowed values, forbidden actions, error paths and security cases. Do not test PHP itself or private details. Keep tests independent (each builds its own data, for example an in-memory SQLite database), fast and deterministic: no real clock, network or random values unless you control them.

## Static analysis and coding standards

**PHPStan** and **Psalm** analyse your code without running it and report type errors, undefined methods and impossible conditions. A higher level means stricter checks; start low and raise it. **PHP-CS-Fixer** or **PHP_CodeSniffer** enforce a coding standard such as PSR-12 automatically so that reviews can focus on design. Running tests, static analysis and the style check in a **continuous integration** pipeline on every push keeps the main branch healthy.

## Performance and maintainability

Measure before optimising. The usual wins are database indexes and avoiding queries inside loops, caching expensive results, enabling OPcache in production and generating an optimised Composer autoloader. For maintainability keep functions short, name things clearly, prefer small classes with one responsibility and handle errors with exceptions.

## Preparing for the final assessment

Review the topics in this order: syntax, types and control flow; functions and arrays; strings and regular expressions; forms and validation; sessions and CSRF; files and JSON; OOP; exceptions; PDO and transactions; authentication and security; REST APIs; Composer, namespaces and MVC; and the security review. For each topic, rewrite one example from memory and explain every line. The final assessment is closed-book in spirit: first answer without looking, then check against the answer key.

## Where to go next

Learn a framework (Laravel or Symfony), read the PHP manual's language reference, practise with small projects, contribute to an open-source package, and follow the security advisories for the tools you use. The habits from this course (validate input, encode output, prepared statements, least privilege, tests) apply in every framework.

#### Example: A data-provider style test of a validator

```php
<?php
declare(strict_types=1);

function is_valid_username(string $name): bool
{
    return preg_match('/^[a-z][a-z0-9_]{2,19}$/D', $name) === 1;
}

/** @return list<array{string, bool}> */
function username_cases(): array
{
    return [
        ['asha', true],
        ['a1_', true],
        ['ab', false],
        ['1abc', false],
        ['Asha', false],
        [str_repeat('a', 20), true],
        [str_repeat('a', 21), false],
        ["asha\n", false],
        ['', false],
        ['rm -rf', false],
    ];
}

$failures = 0;
foreach (username_cases() as $i => [$input, $expected]) {
    $actual = is_valid_username($input);
    $ok = $actual === $expected;
    $failures += $ok ? 0 : 1;
    printf("%2d %-6s %s\n", $i + 1, $ok ? 'PASS' : 'FAIL', json_encode($input));
}
echo $failures === 0 ? "all cases passed\n" : "$failures failed\n";
```

Expected output:

```text
 1 PASS   "asha"
 2 PASS   "a1_"
 3 PASS   "ab"
 4 PASS   "1abc"
 5 PASS   "Asha"
 6 PASS   "aaaaaaaaaaaaaaaaaaaa"
 7 PASS   "aaaaaaaaaaaaaaaaaaaaa"
 8 PASS   "asha\n"
 9 PASS   ""
10 PASS   "rm -rf"
all cases passed
```

The same test logic runs against many inputs, as a PHPUnit data provider would. Case 8 (a trailing newline) is the interesting one: without the `D` modifier PHP's `$` also matches just before a final newline, so `"asha\n"` would be accepted. Writing the test case is how you find this kind of bug; the `D` modifier fixes it.

## Common mistakes

- Writing tests that depend on each other or on the current time.
- Testing only the happy path.
- Ignoring static analysis warnings instead of fixing or documenting them.
- Optimising without measuring.
- Starting the final assessment without reviewing the topics.
