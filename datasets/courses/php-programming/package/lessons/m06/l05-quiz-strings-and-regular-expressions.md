## Learning objectives

- Check your understanding of quoting, interpolation, string functions and regular expressions.

Answer every question before opening the answer key at the end.

## Questions

**Q1.** *(Predict the output)* What does this program print?

```php
<?php
$name = 'Lee';
echo 'Hi $name!';
```

**Q2.** *(Multiple choice (one answer))* Which expression correctly checks whether `$s` contains `"abc"` anywhere, including at position 0?

- A. `if (strpos($s, 'abc'))`
- B. `if (strpos($s, 'abc') !== false)`
- C. `if (strpos($s, 'abc') == true)`
- D. `if (strpos('abc', $s) !== false)`

**Q3.** *(Fill in the blank)* Complete the call so it prints `0042`: `echo str_pad('42', 4, '0', ____);`

**Q4.** *(True or false)* `strlen('café')` returns 4 when the file is saved as UTF-8.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which of these strings interpolate the variable `$user`?

- A. `"Hello $user"`
- B. `'Hello $user'`
- C. A heredoc `<<<EOT ... $user ... EOT`
- D. A nowdoc `<<<'EOT' ... $user ... EOT`

**Q6.** *(Predict the output)* What does this print?

```php
<?php
echo implode('-', explode(',', 'a,b,c'));
```

**Q7.** *(Predict the output)* What does this print?

```php
<?php
printf("%6.2f|", 7.5);
```

**Q8.** *(Find the bug)* This line is a parse error. Why, and how do you fix it?

```php
<?php
$row = ['name' => 'Ana'];
echo "Name: $row['name']";
```

**Q9.** *(Multiple choice (one answer))* Which pattern matches a whole string of exactly five digits?

- A. `/\d{5}/`
- B. `/^\d+$/`
- C. `/^\d{5}$/`
- D. `/[0-9]{1,5}/`

**Q10.** *(Short answer)* What is the difference between `preg_match` and `preg_match_all`?

---

## Answer key

Try every question before reading this part.

**Q1.** `Hi $name!`  
Single quotes do not interpolate, so `$name` is printed literally.

**Q2.** B (`if (strpos($s, 'abc') !== false)`)  
`strpos` can return 0, which is falsy; `!== false` distinguishes 0 from no match. `str_contains` would also work.

**Q3.** `STR_PAD_LEFT`  
Padding on the left puts the zeros before the digits.

**Q4.** False  
`é` uses two bytes in UTF-8, so `strlen` returns 5. `mb_strlen` returns 4.

**Q5.** A (`"Hello $user"`), C (A heredoc `<<<EOT ... $user ... EOT`)  
Double quotes and heredocs interpolate; single quotes and nowdocs do not.

**Q6.** `a-b-c`  
`explode` splits on commas into three elements and `implode` joins them with dashes.

**Q7.** `  7.50|` (two spaces, then 7.50 and a bar)  
`%6.2f` formats 7.5 with two decimals (`7.50`, four characters) and pads it to a width of 6 on the left.

**Q8.** Array elements with quoted keys inside a double-quoted string need braces: `echo "Name: {$row['name']}";`  
Without braces PHP cannot parse `$row['name']` inside the string. Braces mark the full expression.

**Q9.** C (`/^\d{5}$/`)  
Anchors `^` and `$` force the whole string to match, and `\d{5}` means exactly five digits.

**Q10.** `preg_match` stops after the first match and returns 0 or 1; `preg_match_all` finds every non-overlapping match and returns how many it found.  
Use `preg_match` to validate or extract one value and `preg_match_all` to collect all occurrences.
