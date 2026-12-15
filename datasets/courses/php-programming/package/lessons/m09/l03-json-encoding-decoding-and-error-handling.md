## Learning objectives

By the end of this lesson you will be able to:

- convert PHP arrays and objects to JSON and back with `json_encode` and `json_decode`,
- choose the right flags for readable, safe and exact output,
- handle invalid JSON with `JSON_THROW_ON_ERROR`,
- control how your own objects are serialised with `JsonSerializable`.

## What JSON is

**JSON** is a text format for structured data: objects (`{"a": 1}`), arrays, strings, numbers, booleans and `null`. It is the lingua franca of web APIs, configuration files and browser/server communication. PHP maps JSON objects to associative arrays (when you pass `true` as the second argument of `json_decode`) or to `stdClass` objects, JSON arrays to lists, and numbers to `int` or `float`.

## Encoding

`json_encode($value, $flags)` returns a string. Flags worth knowing: `JSON_PRETTY_PRINT` for readable output, `JSON_UNESCAPED_UNICODE` and `JSON_UNESCAPED_SLASHES` for compact human-readable text, `JSON_PRESERVE_ZERO_FRACTION` so `1.0` stays `1.0`, `JSON_THROW_ON_ERROR` to raise `JsonException` instead of returning `false`, and the `JSON_HEX_*` family when the output is embedded in HTML. A PHP **list** (keys 0..n-1) becomes a JSON array and any other array becomes an object, so an empty array is always `[]`; use `new stdClass()` or `JSON_FORCE_OBJECT` when you need `{}`. Floats follow the `serialize_precision` setting, which is `-1` by default and gives the shortest exact representation.

## Decoding and errors

`json_decode($json, true, 512, JSON_THROW_ON_ERROR)` returns an associative array or throws. Without that flag a syntax error returns `null`, which is indistinguishable from the valid JSON text `null` unless you check `json_last_error()`. Always use the throwing flag and catch `JsonException` at the boundary where untrusted JSON enters the program. Large integers beyond `PHP_INT_MAX` become floats unless you pass `JSON_BIGINT_AS_STRING`. After decoding, **validate the shape**: the client controls every key, type and nesting level.

## JsonSerializable

An object is encoded by its public properties. To control the output (hide fields, rename keys, format dates) implement `JsonSerializable::jsonSerialize()` and return the array to be encoded. This keeps the serialisation rules with the class instead of scattering them across controllers.

#### Example: Encoding with flags and decoding to arrays

```php
<?php
declare(strict_types=1);

$product = ['id' => 7, 'name' => 'Café mug', 'price' => 12.0, 'tags' => ['kitchen', 'gift'], 'dims' => null, 'meta' => []];
echo json_encode($product), "\n";
echo json_encode($product, JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION), "\n";
echo json_encode(['a' => 1, 'b' => [1, 2]], JSON_PRETTY_PRINT), "\n";

$json = '{"id": 7, "name": "Mug", "tags": ["a", "b"], "size": {"w": 8.5, "h": 10}}';
$data = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
echo $data['name'], ' ', $data['tags'][1], ' ', $data['size']['w'], "\n";
var_dump($data['size']['h']);
```

Expected output:

```text
{"id":7,"name":"Caf\u00e9 mug","price":12,"tags":["kitchen","gift"],"dims":null,"meta":[]}
{"id":7,"name":"Café mug","price":12.0,"tags":["kitchen","gift"],"dims":null,"meta":[]}
{
    "a": 1,
    "b": [
        1,
        2
    ]
}
Mug b 8.5
int(10)
```

Without `JSON_UNESCAPED_UNICODE` the `é` is written as `\u00e9`. The empty array `meta` becomes `[]`. Decoding with `true` yields nested arrays; whole numbers become `int` and decimals `float`.

#### Example: Handling invalid JSON

```php
<?php
declare(strict_types=1);

function parse(string $text): array
{
    try {
        $data = json_decode($text, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $e) {
        return ['error' => $e->getMessage()];
    }
    return is_array($data) ? $data : ['error' => 'Top level must be an object or array'];
}

print_r(parse('{"ok": true}'));
print_r(parse('{"ok": tru}'));
print_r(parse('{"a": 1,}'));
print_r(parse('"just a string"'));
var_dump(json_decode('null'), json_decode('{bad'));
```

Expected output:

```text
Array
(
    [ok] => 1
)
Array
(
    [error] => Syntax error
)
Array
(
    [error] => Syntax error
)
Array
(
    [error] => Top level must be an object or array
)
NULL
NULL
```

With the throwing flag each syntax problem becomes a `JsonException` you can handle. The last line shows the ambiguity of the default mode: valid `null` and an invalid document both give `null`.

#### Example: JsonSerializable controls the output

```php
<?php
declare(strict_types=1);

final class User implements JsonSerializable
{
    public function __construct(
        private int $id,
        private string $name,
        private string $passwordHash,
        private DateTimeImmutable $createdAt,
    ) {}

    public function jsonSerialize(): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'createdAt' => $this->createdAt->format('Y-m-d'),
        ];   // the password hash is deliberately left out
    }
}

$users = [new User(1, 'Asha', '$2y$10$hash', new DateTimeImmutable('2026-03-05')), new User(2, 'Ravi', '$2y$10$other', new DateTimeImmutable('2026-04-17'))];
echo json_encode(['users' => $users], JSON_PRETTY_PRINT), "\n";
```

Expected output:

```text
{
    "users": [
        {
            "id": 1,
            "name": "Asha",
            "createdAt": "2026-03-05"
        },
        {
            "id": 2,
            "name": "Ravi",
            "createdAt": "2026-04-17"
        }
    ]
}
```

`json_encode` calls `jsonSerialize()` for each object. The sensitive hash never appears, and the date is formatted as a plain string chosen by the class.

## Common mistakes

- Using `json_decode` without checking for errors.
- Treating the decoded structure as trusted and well-formed.
- Expecting an empty array to become `{}`.
- Encoding invalid UTF-8 (this fails; `JSON_INVALID_UTF8_SUBSTITUTE` can help).
- Exposing private data because the object's public properties are encoded automatically.
