<?php
declare(strict_types=1);

function classify(callable $work): string
{
    try {
        $work();
        return 'ok';
    } catch (InvalidArgumentException $e) {
        return 'invalid argument: ' . $e->getMessage();
    } catch (RuntimeException | LogicException $e) {
        return get_class($e) . ': ' . $e->getMessage();
    } catch (Exception $e) {
        return 'other exception: ' . $e->getMessage();
    } finally {
        // cleanup would go here
    }
}

echo classify(fn () => null), "\n";
echo classify(fn () => throw new InvalidArgumentException('bad input')), "\n";
echo classify(fn () => throw new OutOfRangeException('index 9')), "\n";
echo classify(fn () => throw new UnexpectedValueException('odd value')), "\n";
echo classify(fn () => throw new Exception('generic')), "\n";
