## Learning objectives

- Choose the right conditional and loop construct for a problem.
- Trace loops by hand and fix infinite and off-by-one loops.

## Exercise 1 (beginner): FizzBuzz

Print the numbers 1 to 15, but print `Fizz` for multiples of 3, `Buzz` for multiples of 5 and `FizzBuzz` for
multiples of both. Think about the order of your checks: which condition must come first?

## Exercise 2 (intermediate): digits of a number

For `$number = 9071`, use a `while` loop with `% 10` and `intdiv(..., 10)` to compute the sum of its digits
(17), the number of digits (4) and the number written backwards (1709).

## Exercise 3 (advanced): prime numbers

Print all prime numbers up to 50 on one line. A number is prime if it is at least 2 and no number from 2 up to
its square root divides it. Use nested loops and `break` to stop testing as soon as a divisor is found.

## Exercise 4 (debugging): the loop that never ends

This loop should print the odd numbers below 10, but it hangs forever. Explain why and fix it.

```php
<?php
declare(strict_types=1);

$i = 1;
while ($i < 10) {
    if ($i % 2 == 0) {
        continue;
    }
    echo $i, " ";
    $i++;
}
```

**What is wrong:** when `$i` becomes 2, `continue` jumps back to the condition *before* `$i++` runs. `$i` stays 2
forever. Fixes: increment before `continue`, or use a `for` loop whose step always runs, or step by 2 from 1.

## Exercise 5 (real-world scenario): cash machine

A cash machine has notes of 2000, 500, 200, 100, 50, 20 and 10. Given a requested amount, first check it is
positive and a multiple of 10 (otherwise print an error). Then hand out as few notes as possible by taking as
many of the largest note as fit, then the next, and print each note used. Test it with 2780.

#### Example: Solution 1: FizzBuzz

```php
<?php
declare(strict_types=1);

for ($n = 1; $n <= 15; $n++) {
    echo match (true) {
        $n % 15 === 0 => "FizzBuzz",
        $n % 3 === 0 => "Fizz",
        $n % 5 === 0 => "Buzz",
        default => (string) $n,
    }, "\n";
}
```

Expected output:

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

- The check for 15 (both 3 and 5) must come first; otherwise 15 would match the `% 3` arm and print `Fizz`.
- `match (true)` returns the text for the first true condition; `default` turns the number into a string.

#### Example: Solution 2: digits of a number

```php
<?php
declare(strict_types=1);

$number = 9071;
$rest = $number;
$sum = 0;
$digits = 0;
$reversed = 0;

while ($rest > 0) {
    $digit = $rest % 10;
    $sum += $digit;
    $digits++;
    $reversed = $reversed * 10 + $digit;
    $rest = intdiv($rest, 10);
}

echo "Number: $number\n";
echo "Sum of digits: $sum\n";
echo "Digit count: $digits\n";
echo "Reversed: $reversed\n";
```

Expected output:

```text
Number: 9071
Sum of digits: 17
Digit count: 4
Reversed: 1709
```

- `% 10` takes the last digit (1, then 7, then 0, then 9); `intdiv(..., 10)` removes it.
- `$reversed * 10 + $digit` shifts the reversed number left and appends the digit: 1, 17, 170, 1709.
- The loop stops when no digits are left (`$rest` is 0). The original stays in `$number` because we work on a copy.

#### Example: Solution 3: prime numbers up to 50

```php
<?php
declare(strict_types=1);

$primes = "";
for ($n = 2; $n <= 50; $n++) {
    $isPrime = true;
    for ($d = 2; $d * $d <= $n; $d++) {
        if ($n % $d === 0) {
            $isPrime = false;
            break;
        }
    }
    if ($isPrime) {
        $primes .= $n . " ";
    }
}
echo trim($primes), "\n";
```

Expected output:

```text
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47
```

- The outer loop tries every candidate from 2 to 50.
- The inner loop only tests divisors while `$d * $d <= $n`: if a number has a divisor larger than its square root,
  it also has one smaller than it, which would already have been found.
- `break` stops the inner loop at the first divisor; the outer loop continues with the next number.
- `trim` removes the trailing space added after the last prime.

#### Example: Solution 4: fixed odd-number loop

```php
<?php
declare(strict_types=1);

for ($i = 1; $i < 10; $i++) {
    if ($i % 2 === 0) {
        continue;
    }
    echo $i, " ";
}
echo "\n";
```

Expected output:

```text
1 3 5 7 9
```

- In a `for` loop the step `$i++` runs after every pass, including passes ended by `continue`, so the loop
  always progresses.
- `===` replaces `==`; both work here, but strict comparison is the habit to build.

#### Example: Solution 5: cash machine

```php
<?php
declare(strict_types=1);

$amount = 2780;
$notes = [2000, 500, 200, 100, 50, 20, 10];

if ($amount <= 0 || $amount % 10 !== 0) {
    echo "Error: amount must be a positive multiple of 10\n";
} else {
    echo "Dispensing $amount:\n";
    $remaining = $amount;
    $noteCount = 0;
    foreach ($notes as $note) {
        if ($remaining < $note) {
            continue;
        }
        $howMany = intdiv($remaining, $note);
        $remaining -= $howMany * $note;
        $noteCount += $howMany;
        echo "  $note x $howMany\n";
    }
    echo "Notes used: $noteCount\n";
}
```

Expected output:

```text
Dispensing 2780:
  2000 x 1
  500 x 1
  200 x 1
  50 x 1
  20 x 1
  10 x 1
Notes used: 6
```

- The input check comes first, so the main logic only runs for valid amounts.
- For each note, `intdiv` gives how many fit and the remaining amount shrinks. After 2000, 500 and 200, 80 is
  left; 100 does not fit, so `continue` skips it; 50, 20 and 10 finish the job.
- Taking the largest note first is a *greedy* strategy; it gives the fewest notes for this set of notes.
