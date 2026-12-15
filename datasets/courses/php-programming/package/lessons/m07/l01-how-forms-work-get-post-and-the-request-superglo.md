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

#### Example: Reading request data with defaults

```php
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
```

Expected output:

```text
query=php arrays page=2 sort=date
newsletter: yes
NULL
string(1) "2"
```

All values are strings (`'2'` is cast with `(int)` where a number is needed). `??` supplies a default without raising a warning when the key is missing. `isset` is the right test for a checkbox.

#### Example: A handler that is a function, not a script

```php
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
```

Expected output:

```text
Please fill in every field.
Thank you, Ravi. We received 11 characters.
```

`trim` removes accidental spaces. The function returns a string instead of echoing, so it can be called from a test, a script or a web page.

#### Example: Post/Redirect/Get and method detection (simulated)

```php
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
```

Expected output:

```text
render the empty form
header("Location: /thanks.php"); exit;  (after saving 2 fields)
```

In a real script the POST branch would call `header('Location: /thanks.php'); exit;`. The browser then issues a fresh GET for the thanks page, so pressing refresh repeats only the harmless GET.

## Common mistakes

- Reading `$_POST['x']` without checking that the key exists (warning, and `null` in the following code).
- Trusting that a number field contains a number: all input is a string chosen by the client.
- Using GET for actions that change data, which search engines and link prefetchers may trigger.
- Using `$_REQUEST`, which hides whether data came from the URL, the body or a cookie.
- Forgetting `exit` after a redirect, so the rest of the script still runs.
