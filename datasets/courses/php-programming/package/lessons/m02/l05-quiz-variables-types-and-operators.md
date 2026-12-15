## Learning objectives

- Check your understanding of variables, types, conversions, constants and operators.

Answer every question before you read the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which of these is a valid PHP variable name?

- A. `$2nd`
- B. `$first-name`
- C. `$_total`
- D. `total`

**Q2.** *(Predict the output)* What does this print?

```php
<?php
var_dump("2.5" * 2);
```

**Q3.** *(Multiple choice (several answers))* Which values are falsy in PHP?

- A. `"0"`
- B. `[]`
- C. `"0.0"`
- D. `null`
- E. `" "`
- F. `0.0`

**Q4.** *(True or false)* `declare(strict_types=1);` makes `"5" + 3` throw a TypeError.

- True
- False

**Q5.** *(Predict the output)* What does this print?

```php
<?php
$i = 5;
echo $i++, " ", $i, " ", ++$i;
```

**Q6.** *(Multiple choice (one answer))* What is the value of `$x` after `$x = false or true;`?

- A. `true`
- B. `false`
- C. `null`
- D. a parse error

**Q7.** *(Fill in the blank)* Complete the line so `$lang` becomes `"en"` when the key `lang` is missing or null, without a warning: `$lang = $settings["lang"] ____ "en";`

**Q8.** *(Find the bug)* This check never prints `Adult`, even for the input `"18"`. Why, and how do you fix it?

```php
<?php
$age = "18";
if ($age === 18) {
    echo "Adult";
}
```

**Q9.** *(Predict the output)* What does this print?

```php
<?php
echo 3 <=> 7, " ", 7 <=> 7, " ", 9 <=> 7;
```

**Q10.** *(Short answer)* Why should you not compare `0.1 + 0.2` with `0.3` using `==`, and what should you do instead?

---

## Answer key

Try every question before reading this part.

**Q1.** C (`$_total`)  
Variable names start with `$` followed by a letter or underscore. `$2nd` starts with a digit and `$first-name` contains a minus sign; `total` has no `$`.

**Q2.** `float(5)`  
`"2.5"` is a numeric string converted to 2.5; `2.5 * 2` is a float even though the value is whole.

**Q3.** A (`"0"`), B (`[]`), D (`null`), F (`0.0`)  
Falsy values are `false`, `0`, `0.0`, `""`, `"0"`, `[]` and `null`. The string `"0.0"` and a string containing a space are truthy.

**Q4.** False  
Strict types only affect arguments and return values of function calls. Operators still juggle types, so `"5" + 3` is 8.

**Q5.** `5 6 7`  
`$i++` evaluates to the old value 5, then `$i` is 6, then `++$i` increments first and gives 7.

**Q6.** B (`false`)  
`=` has higher precedence than `or`, so `false` is assigned first; the `or` result is thrown away.

**Q7.** `??`  
The null coalescing operator returns the left value if it exists and is not null, otherwise the right one, and never warns about a missing key.

**Q8.** `$age` is the string `"18"` and `===` compares type as well as value, so string vs int is false. Convert once: `$age = (int) $_GET["age"];` (or `(int) "18"`) before comparing.  
Strict comparison never converts types. Convert input explicitly at the point where it enters the program, then use `===`.

**Q9.** `-1 0 1`  
The spaceship operator returns -1 when the left side is smaller, 0 when equal and 1 when larger.

**Q10.** Floats are binary approximations; `0.1 + 0.2` is 0.30000000000000004, so `==` is false. Compare with a tolerance (`abs($a - $b) < 1e-9`) or use integer cents for money.  
Many decimal fractions cannot be stored exactly in binary floating point, so tiny errors make exact equality unreliable.
