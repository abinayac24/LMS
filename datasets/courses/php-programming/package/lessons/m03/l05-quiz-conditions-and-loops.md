## Learning objectives

- Check your understanding of conditional statements, `switch`, `match` and loops.

Answer every question before you read the answer key at the end.

## Questions

**Q1.** *(Predict the output)* What does this print?

```php
<?php
$s = 95;
if ($s >= 50) { echo "C"; }
elseif ($s >= 75) { echo "B"; }
elseif ($s >= 90) { echo "A"; }
```

**Q2.** *(Multiple choice (one answer))* Which loop always runs its body at least once?

- A. `while`
- B. `for`
- C. `do ... while`
- D. `foreach`

**Q3.** *(Multiple choice (several answers))* Which statements about `match` are true?

- A. It compares with `===`
- B. It falls through to the next arm without `break`
- C. It is an expression that returns a value
- D. An unmatched value without `default` throws an error

**Q4.** *(Predict the output)* What does this print?

```php
<?php
$x = 2;
switch ($x) {
    case 1: echo "A";
    case 2: echo "B";
    case 3: echo "C";
}
```

**Q5.** *(True or false)* `switch ("1")` matches `case 1:`.

- True
- False

**Q6.** *(Predict the output)* What does this print?

```php
<?php
for ($i = 1; $i <= 5; $i++) {
    if ($i === 3) { continue; }
    echo $i, " ";
}
```

**Q7.** *(Fill in the blank)* Complete the loop header so it prints 0 2 4 6 8: `for ($i = 0; $i < 10; ____) { echo $i, " "; }`

**Q8.** *(Find the bug)* This should print 1 to 5 but prints 1 to 6. What is wrong?

```php
<?php
$i = 0;
while ($i <= 5) {
    $i++;
    echo $i, " ";
}
```

**Q9.** *(Multiple choice (one answer))* How many times does the inner `echo` run?

```php
<?php
for ($a = 0; $a < 3; $a++) {
    for ($b = 0; $b < 4; $b++) {
        echo "*";
    }
}
```

- A. 3
- B. 4
- C. 7
- D. 12

**Q10.** *(Short answer)* When would you choose `while` over `for`?

---

## Answer key

Try every question before reading this part.

**Q1.** `C`  
The first true branch wins. 95 >= 50 is already true, so `C` is chosen and the later branches are never tested. The ranges are in the wrong order.

**Q2.** C (`do ... while`)  
`do ... while` checks its condition after the body.

**Q3.** A (It compares with `===`), C (It is an expression that returns a value), D (An unmatched value without `default` throws an error)  
`match` compares strictly, returns a value and throws `UnhandledMatchError` when nothing matches. It never falls through.

**Q4.** `BC`  
`2` matches `case 2`; there is no `break`, so execution falls through into `case 3` as well.

**Q5.** True  
`switch` uses loose comparison (`==`), and `"1" == 1` is true.

**Q6.** `1 2 4 5`  
`continue` skips the `echo` for 3; the loop then carries on with 4 and 5.

**Q7.** `$i += 2`  
The step adds 2 each pass, giving 0, 2, 4, 6, 8; 10 fails `$i < 10`.

**Q8.** The condition `$i <= 5` is checked before the increment, but `$i` is printed after `$i++`, so the last pass prints 6. Print before incrementing (`echo $i; $i++;`) or start at 0.  
Trace the last pass: `$i` is 5, the condition is true, `$i++` makes it 6, then 6 is printed. Checking the first and last pass catches off-by-one errors.

**Q9.** D (12)  
The inner loop runs 4 times for each of the 3 outer passes: 3 x 4 = 12.

**Q10.** When the number of passes is not known in advance and the loop runs until a condition changes (e.g. until a balance doubles or input ends).  
`for` is clearest for counting a known number of steps; `while` expresses 'repeat until'.
