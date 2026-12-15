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
