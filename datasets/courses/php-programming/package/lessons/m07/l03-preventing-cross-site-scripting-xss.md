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

#### Example: Escaping untrusted text

```php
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
```

Expected output:

```text
<p><script>alert("hacked")</script> Nice <b>post</b> & "great"</p>
<p>&lt;script&gt;alert(&quot;hacked&quot;)&lt;/script&gt; Nice &lt;b&gt;post&lt;/b&gt; &amp; &quot;great&quot;</p>
<input value="O&#039;Brien &quot; onfocus=&quot;evil()">
```

The first line shows what an unescaped template would produce. The escaped version turns every special character into an entity, so the browser displays the text instead of executing it. In the attribute example the quotes are escaped, so the value cannot end the attribute and add an `onfocus` handler.

#### Example: Context-specific encoding: URL and JavaScript

```php
<?php
declare(strict_types=1);

$search = 'cats & dogs/<3';
echo 'https://shop.example/search?' . http_build_query(['q' => $search, 'page' => 2]) . "\n";
echo 'segment: ' . rawurlencode($search) . "\n";

$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT;
$user = ['name' => '</script><script>alert(1)</script>', 'id' => 7];
echo '<script>const user = ' . json_encode($user, $flags) . ";</script>\n";
```

Expected output:

```text
https://shop.example/search?q=cats+%26+dogs%2F%3C3&page=2
segment: cats%20%26%20dogs%2F%3C3
<script>const user = {"name":"\u003C\/script\u003E\u003Cscript\u003Ealert(1)\u003C\/script\u003E","id":7};</script>
```

URL parts need URL encoding, not HTML escaping. For data inside a script block `json_encode` with the `JSON_HEX_*` flags writes `<` as `\u003C`, so a closing `</script>` in the data cannot end the block.

#### Example: A tiny escaped template

```php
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
```

Expected output:

```text
<ul>
  <li><strong>Asha</strong>: Great article!</li>
  <li><strong>&lt;img src=x onerror=steal()&gt;</strong>: I &lt;3 PHP &amp; XSS tests</li>
</ul>
```

Every dynamic value passes through `e()`; the static HTML is written by the developer. The hostile author name is displayed as harmless text.

## Common mistakes

- Escaping on input and storing the escaped text: it is then double-escaped later or wrong in other contexts. Store raw data, escape on output.
- Forgetting `ENT_QUOTES` or the character set.
- Escaping the whole page string once instead of each value (this also escapes your own tags).
- Using HTML escaping for URLs or JavaScript contexts.
- Printing `$_SERVER['PHP_SELF']` or `REQUEST_URI` unescaped in a form action.
