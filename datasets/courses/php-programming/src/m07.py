"""PHP-101 Module 7: HTML Forms, GET/POST, validation and XSS prevention."""

from h import A, C, L, MOD, Q, links

L1 = L("How Forms Work: GET, POST and the Request Superglobals", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what a browser sends when a form is submitted with GET and with POST,
- read submitted values from `$_GET`, `$_POST` and `$_SERVER`,
- decide whether a form should use GET or POST,
- write form-handling code as a function that takes the submitted data as an argument so it can be tested without a browser.

## From a form to a request

An HTML form collects values and, when the user presses the submit button, the browser builds an **HTTP request**. The form's `method` attribute selects the verb and `action` selects the URL. Every input with a `name` attribute becomes one key/value pair; inputs without a name are not sent. Unchecked checkboxes are not sent at all, which is why the existence of a key (not only its value) matters.

With **GET** the pairs are appended to the URL as a query string (`/search.php?q=php&page=2`). The values are visible in the address bar, stored in browser history and server logs, and can be bookmarked. With **POST** the pairs travel in the request body: they are not part of the URL, the size limit is much larger and the request is not repeated automatically when a user presses the back button. The rule of thumb is that GET is for reading data (searching, filtering, paging) and POST is for changing data (registering, ordering, uploading). Never send passwords or tokens with GET.

## The superglobals

PHP parses the request before your script starts and fills several arrays that are available everywhere, which is why they are called **superglobals**:

| Array | Contents |
|---|---|
| `$_GET` | query-string parameters |
| `$_POST` | parameters of an `application/x-www-form-urlencoded` or `multipart/form-data` body |
| `$_REQUEST` | GET + POST + cookies merged (avoid it, the source of a value becomes unclear) |
| `$_SERVER` | request metadata such as `REQUEST_METHOD`, `REQUEST_URI`, `HTTP_USER_AGENT` |
| `$_FILES` | uploaded files |

All submitted values arrive as **strings** (or arrays of strings for names like `tags[]`), whatever the field looked like in the browser. A number field still delivers `"42"`, and an empty text field delivers `""`, not `null`. A parameter the browser did not send is simply absent, so reading `$_POST['age']` without a check raises a warning; use the null coalescing operator `??` to provide a default.

## Detecting the request method

A single script often shows the form on GET and processes it on POST. The method is in `$_SERVER['REQUEST_METHOD']`. After processing a successful POST the usual pattern is to **redirect** with a `Location` header so that refreshing the page does not resubmit the form (Post/Redirect/Get).

## Writing testable form code

Code that reads superglobals directly cannot be run from the command line. Instead, pass the data in: `function handle(array $post): array`. In production you call `handle($_POST)`, in tests and in this course you call it with a hand-made array. The logic is identical and you can verify it without a web server. The few examples that genuinely need a browser are marked and explain how to start the built-in server with `php -S localhost:8000`.
""", code=[
    C("Reading request data with defaults", r"""
<?php
declare(strict_types=1);

// Simulated request data (in a real script these arrays are filled by PHP).
$_GET  = ['q' => 'php arrays', 'page' => '2'];
$_POST = ['name' => 'Maya', 'newsletter' => 'on'];

$query = $_GET['q'] ?? '';
$page = (int) ($_GET['page'] ?? 1);
$sort = $_GET['sort'] ?? 'date';          // not sent: default is used
$wantsNewsletter = isset($_POST['newsletter']);   // checkbox: key present only when ticked
$age = $_POST['age'] ?? null;             // not sent at all

echo "query=$query page=$page sort=$sort\n";
echo 'newsletter: ' . ($wantsNewsletter ? 'yes' : 'no') . "\n";
var_dump($age);
var_dump($_GET['page']);
""", r"""
query=php arrays page=2 sort=date
newsletter: yes
NULL
string(1) "2"
""", "All values are strings (`'2'` is cast with `(int)` where a number is needed). `??` supplies a default without raising a warning when the key is missing. `isset` is the right test for a checkbox."),
    C("A handler that is a function, not a script", r"""
<?php
declare(strict_types=1);

/** @param array<string,mixed> $post */
function handle_contact(array $post): string
{
    $name = trim((string) ($post['name'] ?? ''));
    $message = trim((string) ($post['message'] ?? ''));
    if ($name === '' || $message === '') {
        return 'Please fill in every field.';
    }
    return 'Thank you, ' . $name . '. We received ' . strlen($message) . ' characters.';
}

echo handle_contact([]), "\n";
echo handle_contact(['name' => '  Ravi ', 'message' => 'Hello there']), "\n";
""", r"""
Please fill in every field.
Thank you, Ravi. We received 11 characters.
""", "`trim` removes accidental spaces. The function returns a string instead of echoing, so it can be called from a test, a script or a web page."),
    C("Post/Redirect/Get and method detection (simulated)", r"""
<?php
declare(strict_types=1);

function route(string $method, array $post): string
{
    if ($method === 'POST') {
        // ... validate and save, then redirect so a refresh does not resubmit
        return 'header("Location: /thanks.php"); exit;  (after saving ' . count($post) . ' fields)';
    }
    return 'render the empty form';
}

echo route('GET', []), "\n";
echo route('POST', ['a' => '1', 'b' => '2']), "\n";
""", r"""
render the empty form
header("Location: /thanks.php"); exit;  (after saving 2 fields)
""", "In a real script the POST branch would call `header('Location: /thanks.php'); exit;`. The browser then issues a fresh GET for the thanks page, so pressing refresh repeats only the harmless GET."),
], after=r"""
## Common mistakes

- Reading `$_POST['x']` without checking that the key exists (warning, and `null` in the following code).
- Trusting that a number field contains a number: all input is a string chosen by the client.
- Using GET for actions that change data, which search engines and link prefetchers may trigger.
- Using `$_REQUEST`, which hides whether data came from the URL, the body or a cookie.
- Forgetting `exit` after a redirect, so the rest of the script still runs.
""", links=links("forms", "external", "get", "post", "server", "mdn_methods"))

L2 = L("Validating and Sanitising Input", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between validation, sanitising and escaping,
- validate text, numbers, e-mail addresses and choices with `filter_var` and explicit rules,
- collect all validation errors and report them together,
- keep the user's input in the form after a failed submission.

## Never trust the client

Anything in a request can be forged: a script can send any value for any field, and browser-side checks such as `required` or `type="email"` only help honest users. **Server-side validation is mandatory.** Three terms are often mixed up:

- **Validation** decides whether the input is acceptable (is it a valid e-mail, is the age between 18 and 120?). Rejected input is returned to the user with an error message.
- **Sanitising** changes the input to make it acceptable (trimming spaces, removing non-digits). Use it carefully: silently altering data can hide mistakes.
- **Escaping** protects a particular *output context* (HTML, SQL, shell). It is done when the data is output, not when it is received, and is covered in the next lesson.

## Rules for every field

Decide for each field: is it required, which type is expected, what length or range is allowed, and which values are legal. Convert early to the real type (`(int)`, `filter_var(..., FILTER_VALIDATE_INT)`) so later code does not deal with strings. Prefer **allow lists** (`in_array($value, ['small', 'medium', 'large'], true)`) over deny lists, and always pass `true` as the third argument of `in_array` to compare strictly.

## filter_var

`filter_var($value, FILTER_VALIDATE_EMAIL)` returns the value when it is valid and `false` otherwise; `FILTER_VALIDATE_INT` accepts options such as `min_range` and `max_range` and returns the integer. Use `FILTER_NULL_ON_FAILURE` with booleans to tell `false` from invalid. Remember that `filter_var` returning `0` for the integer 0 is falsy: compare with `=== false`.

## Collecting errors

A good form reports all problems at once. Build an `$errors` array indexed by field name; if it is empty the data is valid. Keep the cleaned values in a separate `$old` array so the form can show what the user typed (a **sticky form**).

## Multi-byte text

Names contain accented and non-Latin characters. `strlen` counts bytes, `mb_strlen` counts characters; use the `mb_` functions for length checks on user text.
""", code=[
    C("Validating a registration form", r"""
<?php
declare(strict_types=1);

/**
 * @param array<string,mixed> $in
 * @return array{values: array<string,mixed>, errors: array<string,string>}
 */
function validate_registration(array $in): array
{
    $errors = [];
    $name = trim((string) ($in['name'] ?? ''));
    $email = trim((string) ($in['email'] ?? ''));
    $age = filter_var($in['age'] ?? '', FILTER_VALIDATE_INT, ['options' => ['min_range' => 18, 'max_range' => 120]]);
    $plan = (string) ($in['plan'] ?? '');

    if ($name === '' || mb_strlen($name) > 50) {
        $errors['name'] = 'Name is required and must be at most 50 characters.';
    }
    if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
        $errors['email'] = 'Enter a valid e-mail address.';
    }
    if ($age === false) {
        $errors['age'] = 'Age must be a whole number from 18 to 120.';
    }
    if (!in_array($plan, ['free', 'pro', 'team'], true)) {
        $errors['plan'] = 'Choose one of the listed plans.';
    }
    return ['values' => ['name' => $name, 'email' => $email, 'age' => $age, 'plan' => $plan], 'errors' => $errors];
}

$good = validate_registration(['name' => ' Ananya ', 'email' => 'ananya@example.com', 'age' => '29', 'plan' => 'pro']);
echo 'valid: ', json_encode($good['values']), "\n";

$bad = validate_registration(['name' => '', 'email' => 'not-an-email', 'age' => '17', 'plan' => 'gold']);
foreach ($bad['errors'] as $field => $message) {
    echo "$field: $message\n";
}
""", r"""
valid: {"name":"Ananya","email":"ananya@example.com","age":29,"plan":"pro"}
name: Name is required and must be at most 50 characters.
email: Enter a valid e-mail address.
age: Age must be a whole number from 18 to 120.
plan: Choose one of the listed plans.
""", "Every field has its own rule and error message; all problems are collected before reporting. `filter_var` with `min_range` and `max_range` both validates and converts the age to an `int`; `in_array(..., true)` is the allow list for the plan."),
    C("Multi-byte length and sanitising helpers", r"""
<?php
declare(strict_types=1);

$name = 'Zoë Åström';
echo 'strlen: ', strlen($name), ', mb_strlen: ', mb_strlen($name), "\n";

function digits_only(string $s): string
{
    return preg_replace('/\D+/', '', $s) ?? '';
}

echo digits_only('+91 (98765) 43-210'), "\n";
var_dump(filter_var('0', FILTER_VALIDATE_INT));
var_dump(filter_var('12abc', FILTER_VALIDATE_INT));
var_dump(filter_var('yes', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
var_dump(filter_var('maybe', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
""", r"""
strlen: 13, mb_strlen: 10
919876543210
int(0)
bool(false)
bool(true)
NULL
""", "`strlen` counts bytes (the accented letters use two), `mb_strlen` counts characters. A valid `0` is returned as `int(0)`, which is falsy, so always compare with `=== false`. With `FILTER_NULL_ON_FAILURE` an invalid boolean string gives `NULL`, not `false`."),
    C("Sticky values and an error summary", r"""
<?php
declare(strict_types=1);

function field(string $name, array $old, array $errors): string
{
    $value = $old[$name] ?? '';
    $html = '<input name="' . $name . '" value="' . htmlspecialchars((string) $value, ENT_QUOTES, 'UTF-8') . '">';
    if (isset($errors[$name])) {
        $html .= ' <span class="error">' . htmlspecialchars($errors[$name], ENT_QUOTES, 'UTF-8') . '</span>';
    }
    return $html;
}

$old = ['email' => 'bad"address'];
$errors = ['email' => 'Enter a valid e-mail address.'];
echo field('email', $old, $errors), "\n";
echo field('name', $old, $errors), "\n";
""", r"""
<input name="email" value="bad&quot;address"> <span class="error">Enter a valid e-mail address.</span>
<input name="name" value="">
""", "The user's earlier input is placed back into the field after being escaped; the quote in `bad\"address` becomes `&quot;` so it cannot break out of the attribute. Escaping is covered in depth in the next lesson."),
], after=r"""
## Common mistakes

- Validating only in JavaScript or with `required` attributes.
- Treating `filter_var(...)` results as booleans and rejecting a valid `0`.
- Using `strlen` for the length of names and messages.
- Stopping at the first error instead of reporting all of them.
- Using a deny list (`!= 'admin'`) where an allow list is possible.
""", links=links("filter", "filter_var", "mbstring", "owasp_xss"))

L3 = L("Preventing Cross-Site Scripting (XSS)", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how a stored or reflected XSS attack works,
- escape output with `htmlspecialchars` for HTML text and attribute contexts,
- choose the right escaping for HTML, URLs and JSON in script blocks,
- write a small output helper and use it consistently.

## What XSS is

**Cross-site scripting** happens when text supplied by one user is inserted into an HTML page without escaping, so the browser treats it as markup. A comment containing `<script>` or an `onerror` attribute then runs in the browsers of everyone who views the page, with access to their session cookie, their forms and their data. It is *reflected* when the payload comes from the current request (a search term echoed back) and *stored* when it is saved first (a comment or profile). It is one of the most frequent web vulnerabilities, and fixing it is simple and mechanical.

## The rule: escape on output

Escape data **at the moment it is written into a particular context**, using the function for that context:

| Context | Function |
|---|---|
| HTML text and quoted attributes | `htmlspecialchars($s, ENT_QUOTES \| ENT_SUBSTITUTE, 'UTF-8')` |
| A value inside a URL query string | `rawurlencode($s)` or `http_build_query($array)` |
| A JavaScript value in an inline script | `json_encode($v, JSON_HEX_TAG \| JSON_HEX_AMP \| JSON_HEX_APOS \| JSON_HEX_QUOT)` |

`htmlspecialchars` turns `& < > " '` into entities. Without `ENT_QUOTES` the single quote is not converted, which matters for attributes written with single quotes. Always pass the character set. Never "clean" input by deleting `<script>`: attackers have countless variations, and legitimate text may contain `<`.

## An output helper

Typing the long call everywhere invites mistakes. Define one short function (`e()`) and use it for every dynamic value in a template. Template engines such as Twig or Blade escape automatically and make the unescaped case the exception, which is the safer default.

## Allowing some HTML

If users must be able to format text, accept a restricted markup language (Markdown) and convert it with a library that sanitises output, or use a dedicated HTML sanitiser. Do not write your own filter with regular expressions.

## Defence in depth

Escaping is the primary defence. A **Content-Security-Policy** header limits where scripts may load from, and `HttpOnly` cookies (next module) keep session ids away from scripts. These reduce damage but do not replace escaping.
""", code=[
    C("Escaping untrusted text", r"""
<?php
declare(strict_types=1);

function e(string $s): string
{
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

$comment = '<script>alert("hacked")</script> Nice <b>post</b> & "great"';
echo '<p>' . $comment . "</p>\n";          // unsafe: the browser would run the script
echo '<p>' . e($comment) . "</p>\n";       // safe: shown as text
echo '<input value="' . e("O'Brien \" onfocus=\"evil()") . '">' . "\n";
""", r"""
<p><script>alert("hacked")</script> Nice <b>post</b> & "great"</p>
<p>&lt;script&gt;alert(&quot;hacked&quot;)&lt;/script&gt; Nice &lt;b&gt;post&lt;/b&gt; &amp; &quot;great&quot;</p>
<input value="O&#039;Brien &quot; onfocus=&quot;evil()">
""", "The first line shows what an unescaped template would produce. The escaped version turns every special character into an entity, so the browser displays the text instead of executing it. In the attribute example the quotes are escaped, so the value cannot end the attribute and add an `onfocus` handler."),
    C("Context-specific encoding: URL and JavaScript", r"""
<?php
declare(strict_types=1);

$search = 'cats & dogs/<3';
echo 'https://shop.example/search?' . http_build_query(['q' => $search, 'page' => 2]) . "\n";
echo 'segment: ' . rawurlencode($search) . "\n";

$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT;
$user = ['name' => '</script><script>alert(1)</script>', 'id' => 7];
echo '<script>const user = ' . json_encode($user, $flags) . ";</script>\n";
""", r"""
https://shop.example/search?q=cats+%26+dogs%2F%3C3&page=2
segment: cats%20%26%20dogs%2F%3C3
<script>const user = {"name":"\u003C\/script\u003E\u003Cscript\u003Ealert(1)\u003C\/script\u003E","id":7};</script>
""", "URL parts need URL encoding, not HTML escaping. For data inside a script block `json_encode` with the `JSON_HEX_*` flags writes `<` as `\\u003C`, so a closing `</script>` in the data cannot end the block."),
    C("A tiny escaped template", r"""
<?php
declare(strict_types=1);

function e(string $s): string
{
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function render_comments(array $comments): string
{
    $out = "<ul>\n";
    foreach ($comments as $c) {
        $out .= '  <li><strong>' . e($c['author']) . '</strong>: ' . e($c['text']) . "</li>\n";
    }
    return $out . "</ul>\n";
}

echo render_comments([
    ['author' => 'Asha', 'text' => 'Great article!'],
    ['author' => '<img src=x onerror=steal()>', 'text' => 'I <3 PHP & XSS tests'],
]);
""", r"""
<ul>
  <li><strong>Asha</strong>: Great article!</li>
  <li><strong>&lt;img src=x onerror=steal()&gt;</strong>: I &lt;3 PHP &amp; XSS tests</li>
</ul>
""", "Every dynamic value passes through `e()`; the static HTML is written by the developer. The hostile author name is displayed as harmless text."),
], after=r"""
## Common mistakes

- Escaping on input and storing the escaped text: it is then double-escaped later or wrong in other contexts. Store raw data, escape on output.
- Forgetting `ENT_QUOTES` or the character set.
- Escaping the whole page string once instead of each value (this also escapes your own tags).
- Using HTML escaping for URLs or JavaScript contexts.
- Printing `$_SERVER['PHP_SELF']` or `REQUEST_URI` unescaped in a form action.
""", links=links("htmlspecialchars", "owasp_xss", "security"))

practice = L("Practice: Forms, Validation and Escaping Exercises", 60, r"""
## Learning objectives

- Apply request handling, validation and escaping to graded exercises, from simple defaults to a rule-driven validator.
- Recognise and fix the typical beginner bugs in form code.

## How to use this lesson

Every exercise is a function that receives the submitted data as an array. Run it with the sample inputs shown; for the browser parts start the built-in server (`php -S localhost:8000`) and open a form that posts to your script.

## Beginner

**B1.** Write `greeting(array $get): string` that returns `Hello, <name>!` using `$get['name']`, or `Hello, guest!` when the name is missing or empty. The output must be HTML-escaped.

**B2.** Write `is_checked(array $post, string $field): bool` for checkboxes.

## Intermediate

**I1.** Write `validate_login(array $post)` that requires a username of 3 to 20 letters or digits (regular expression) and a password of at least 8 characters. Return the list of errors.

**I2.** Write `parse_quantity(mixed $raw): ?int` that accepts positive integers up to 99 (as strings or integers) and returns `null` otherwise.

## Advanced

**A1.** Build a reusable `validate` function that takes `$data` and a rule table (`['age' => ['required', 'int:18:120']]`) and returns the errors for all fields.

## Debugging exercise

```php
$age = $_POST['age'];
if (!filter_var($age, FILTER_VALIDATE_INT)) {
    echo 'Invalid age';
}
```

**What is wrong?** Two bugs: a missing key raises a warning, and `filter_var('0', FILTER_VALIDATE_INT)` returns `0`, which is falsy, so a valid `0` is reported as invalid. Use `$_POST['age'] ?? ''` and compare with `=== false`.

## Real-world scenario: product search page

A shop search page takes `q`, `category` and `page` from the query string. `q` is free text (escape it when you echo it back), `category` must be one of a fixed list and `page` must be a positive integer defaulting to 1. Return the normalised values and a headline such as `Results for "..."`.
""", code=[
    C("B1/B2 solution", r"""
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function greeting(array $get): string
{
    $name = trim((string) ($get['name'] ?? ''));
    return 'Hello, ' . ($name === '' ? 'guest' : e($name)) . '!';
}

function is_checked(array $post, string $field): bool
{
    return isset($post[$field]);
}

echo greeting([]), "\n", greeting(['name' => ' <b>Eve</b> ']), "\n";
var_dump(is_checked(['news' => 'on'], 'news'), is_checked([], 'news'));
""", r"""
Hello, guest!
Hello, &lt;b&gt;Eve&lt;/b&gt;!
bool(true)
bool(false)
""", "The escaped name is shown as text even though it contains tags."),
    C("I1/I2 solution", r"""
<?php
declare(strict_types=1);

/** @return list<string> */
function validate_login(array $post): array
{
    $errors = [];
    $user = (string) ($post['username'] ?? '');
    $pass = (string) ($post['password'] ?? '');
    if (preg_match('/^[A-Za-z0-9]{3,20}$/', $user) !== 1) {
        $errors[] = 'Username must be 3-20 letters or digits.';
    }
    if (mb_strlen($pass) < 8) {
        $errors[] = 'Password must be at least 8 characters.';
    }
    return $errors;
}

function parse_quantity(mixed $raw): ?int
{
    $n = filter_var($raw, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 99]]);
    return $n === false ? null : $n;
}

print_r(validate_login(['username' => 'ab', 'password' => 'short']));
print_r(validate_login(['username' => 'asha99', 'password' => 'long-enough']));
var_dump(parse_quantity('12'), parse_quantity(0), parse_quantity('100'), parse_quantity('7x'));
""", r"""
Array
(
    [0] => Username must be 3-20 letters or digits.
    [1] => Password must be at least 8 characters.
)
Array
(
)
int(12)
NULL
NULL
NULL
""", "The regular expression is anchored with `^` and `$` so the whole string must match. `parse_quantity` returns `null` for anything outside 1 to 99."),
    C("A1 solution: rule-driven validator", r"""
<?php
declare(strict_types=1);

/**
 * Rules: 'required', 'int:min:max', 'max:n', 'email'.
 * @return array<string,string>
 */
function validate(array $data, array $rules): array
{
    $errors = [];
    foreach ($rules as $field => $fieldRules) {
        $value = trim((string) ($data[$field] ?? ''));
        foreach ($fieldRules as $rule) {
            [$name, $a, $b] = array_pad(explode(':', $rule), 3, null);
            $message = match ($name) {
                'required' => $value === '' ? "$field is required" : null,
                'int' => ($value !== '' && filter_var($value, FILTER_VALIDATE_INT, ['options' => ['min_range' => (int) $a, 'max_range' => (int) $b]]) === false)
                    ? "$field must be a whole number from $a to $b" : null,
                'max' => mb_strlen($value) > (int) $a ? "$field must be at most $a characters" : null,
                'email' => ($value !== '' && filter_var($value, FILTER_VALIDATE_EMAIL) === false) ? "$field must be a valid e-mail" : null,
            };
            if ($message !== null) {
                $errors[$field] = $message;
                break;    // first failing rule per field
            }
        }
    }
    return $errors;
}

$rules = ['name' => ['required', 'max:10'], 'age' => ['required', 'int:18:120'], 'mail' => ['email']];
print_r(validate(['name' => 'Bartholomew-Longname', 'age' => '15', 'mail' => 'x@'], $rules));
print_r(validate(['name' => 'Eva', 'age' => '33', 'mail' => ''], $rules));
""", r"""
Array
(
    [name] => name must be at most 10 characters
    [age] => age must be a whole number from 18 to 120
    [mail] => mail must be a valid e-mail
)
Array
(
)
""", "The rule table is data, so new forms need no new code. `match` returns a message or `null` for every rule; the loop keeps the first failure per field."),
    C("Scenario solution: search parameters", r"""
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function search_params(array $get): array
{
    $q = trim((string) ($get['q'] ?? ''));
    $category = in_array($get['category'] ?? '', ['books', 'games', 'music'], true) ? $get['category'] : 'all';
    $page = filter_var($get['page'] ?? 1, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
    $page = $page === false ? 1 : $page;
    $headline = $q === '' ? 'All items' : 'Results for "' . e($q) . '"';
    return compact('q', 'category', 'page', 'headline');
}

print_r(search_params(['q' => 'php <3', 'category' => 'books', 'page' => '3']));
print_r(search_params(['category' => 'weapons', 'page' => '-4']));
""", r"""
Array
(
    [q] => php <3
    [category] => books
    [page] => 3
    [headline] => Results for "php &lt;3"
)
Array
(
    [q] => 
    [category] => all
    [page] => 1
    [headline] => All items
)
""", "Unknown categories fall back to `all`, invalid pages to 1, and the headline escapes the search term before echoing it."),
])

quiz = L("Quiz: Forms, Validation and XSS", 20, r"""
## Learning objectives

- Check your understanding of request data, validation and output escaping.
""", quiz=[
    Q("mcq", "Which HTTP method should a login form use?", 1,
      "POST keeps credentials out of the URL, browser history and server logs.",
      options=["GET", "POST", "Either, it makes no difference", "HEAD"]),
    Q("truefalse", "An unchecked checkbox is sent as an empty value.", False,
      "Unchecked checkboxes are not sent at all; test with `isset`."),
    Q("output", "What does `var_dump(filter_var('0', FILTER_VALIDATE_INT));` print?", "int(0)",
      "The string is a valid integer; the result `0` is falsy, so compare with `=== false`."),
    Q("mcq", "When should output be escaped?", 2,
      "Escaping depends on the output context, so it is done where the data is written.",
      options=["When it is received", "When it is saved", "When it is written into HTML", "Never, if validation passed"]),
    Q("multi", "Which of these protect against stored XSS?", [0, 3],
      "Escaping on output and a Content-Security-Policy reduce XSS risk; removing `<script>` with `str_replace` is easy to bypass, and client-side validation is not under the server's control.",
      options=["htmlspecialchars on output", "Removing <script> with str_replace", "Client-side validation only", "A Content-Security-Policy as an extra layer"]),
    Q("fill", "Complete: `htmlspecialchars($s, ENT_QUOTES, '___')`", "UTF-8",
      "Always name the character set."),
    Q("debug", "A search page shows `Results for <?= $_GET['q'] ?>`. What is the bug?", "The value is output without escaping, so `?q=<script>...` runs script (reflected XSS).",
      "Wrap it with `htmlspecialchars(..., ENT_QUOTES, 'UTF-8')`."),
    Q("short", "Why is `in_array($v, $allowed)` without the third argument risky?", "Loose comparison can treat different values as equal (for example `'1e1'` and `'10'`).",
      "Pass `true` for strict comparison."),
    Q("truefalse", "`mb_strlen` counts characters while `strlen` counts bytes.", True,
      "For UTF-8 text with accents or non-Latin letters the two differ."),
])

assignment = L("Assignment: Event Registration Form Handler", 60, r"""
## Learning objectives

- Build a complete, testable form handler with validation, sticky values and escaped output.
- Keep request handling separate from rendering so every part can be verified from the command line.
- Demonstrate the handler with valid, invalid and hostile input, and explain what each case proves.

## Context

This assignment brings together everything in the module: reading request data, validating every field on the server, reporting all errors at once, keeping what the user typed, and escaping every value that is written into HTML. Work through it in the order of the requirements and run your script after each function.
""", assignment=A(
    "Event registration handler",
    r"""
A community centre needs an event registration form. Write the PHP logic as functions so it can be tested from the command line: validate the submission, return the cleaned values and the errors, and render a confirmation or the form again with the errors.
""",
    [
        "Fields: `name` (1-50 characters), `email` (valid), `tickets` (integer 1-5), `session` (one of `morning`, `afternoon`, `evening`) and optional `newsletter` checkbox.",
        "`validate_registration(array $post): array{values, errors}` collects all errors.",
        "`render(array $values, array $errors): string` returns the HTML form with sticky, escaped values and an error list.",
        "`confirmation(array $values): string` returns an escaped one-line summary.",
        "Demonstrate three submissions: valid, invalid, and a hostile name containing HTML.",
    ],
    [("Validation rules complete and correct", 30), ("All errors reported together", 15), ("Sticky and escaped output", 25),
     ("Functions are testable (no superglobals inside)", 15), ("Code clarity and strict types", 15)],
    ["Use `filter_var` with `FILTER_VALIDATE_INT` and options for the ticket count.",
     "Escape values only when they are written into HTML."],
    C("Registration handler reference solution", r"""
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function validate_registration(array $post): array
{
    $errors = [];
    $name = trim((string) ($post['name'] ?? ''));
    $email = trim((string) ($post['email'] ?? ''));
    $tickets = filter_var($post['tickets'] ?? '', FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 5]]);
    $session = (string) ($post['session'] ?? '');
    $newsletter = isset($post['newsletter']);

    if ($name === '' || mb_strlen($name) > 50) { $errors['name'] = 'Name is required (max 50 characters).'; }
    if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) { $errors['email'] = 'A valid e-mail is required.'; }
    if ($tickets === false) { $errors['tickets'] = 'Tickets must be a number from 1 to 5.'; }
    if (!in_array($session, ['morning', 'afternoon', 'evening'], true)) { $errors['session'] = 'Pick a session.'; }

    return ['values' => compact('name', 'email', 'tickets', 'session', 'newsletter'), 'errors' => $errors];
}

function render(array $values, array $errors): string
{
    $html = "<form method=\"post\">\n";
    foreach ($errors as $field => $message) {
        $html .= '  <p class="error">' . e($message) . "</p>\n";
    }
    $html .= '  <input name="name" value="' . e((string) $values['name']) . "\">\n";
    $html .= '  <input name="email" value="' . e((string) $values['email']) . "\">\n";
    return $html . "</form>\n";
}

function confirmation(array $v): string
{
    return sprintf('%s booked %d ticket(s) for the %s session.', e($v['name']), $v['tickets'], e($v['session']));
}

$ok = validate_registration(['name' => 'Meera', 'email' => 'meera@example.com', 'tickets' => '2', 'session' => 'evening']);
echo $ok['errors'] === [] ? confirmation($ok['values']) : render($ok['values'], $ok['errors']), "\n";

$bad = validate_registration(['name' => '', 'email' => 'nope', 'tickets' => '9', 'session' => 'night']);
echo render($bad['values'], $bad['errors']);

$evil = validate_registration(['name' => '<script>x()</script>', 'email' => 'e@example.com', 'tickets' => '1', 'session' => 'morning']);
echo confirmation($evil['values']), "\n";
""", r"""
Meera booked 2 ticket(s) for the evening session.
<form method="post">
  <p class="error">Name is required (max 50 characters).</p>
  <p class="error">A valid e-mail is required.</p>
  <p class="error">Tickets must be a number from 1 to 5.</p>
  <p class="error">Pick a session.</p>
  <input name="name" value="">
  <input name="email" value="nope">
</form>
&lt;script&gt;x()&lt;/script&gt; booked 1 ticket(s) for the morning session.
""", "The first call is valid, so the confirmation is shown. The second fails every rule and the form is rendered again with four error messages. The third shows that a hostile name is escaped in the confirmation."),
))

MODULE = MOD("HTML Forms, GET/POST, Validation and XSS Prevention",
             "How browsers submit data, reading request data safely, server-side validation, sticky forms and output escaping against cross-site scripting.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Forms and request data",
             concepts_desc="Requests, validation and escaping with runnable examples.")
