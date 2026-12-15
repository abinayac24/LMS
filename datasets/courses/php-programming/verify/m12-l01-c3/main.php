<?php
declare(strict_types=1);

final class ConfigError extends RuntimeException {}

function read_config(string $json): array
{
    try {
        return json_decode($json, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $e) {
        throw new ConfigError('Configuration is not valid JSON', 1001, $e);
    }
}

try {
    read_config('{"debug": }');
} catch (ConfigError $e) {
    echo get_class($e), ' (code ', $e->getCode(), '): ', $e->getMessage(), "\n";
    echo 'caused by ', get_class($e->getPrevious()), ': ', $e->getPrevious()->getMessage(), "\n";
    echo 'thrown at line ', $e->getLine(), ' of ', basename($e->getFile()), "\n";
}
