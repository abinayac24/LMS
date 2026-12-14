## Exercises

**1. Swap.** Set `a = 5` and `b = 9`, swap them without a third variable and print both.

**2. Initials.** Given `first = "Grace"` and `last = "Hopper"`, print the initials in capitals
(`GH`).

**3. Reverse and shout.** Given `word = "level"`, print it reversed in upper case. Then print
whether the reversed word equals the original (`True`/`False`).

**4. Receipt line.** With `item = "Notebook"`, `qty = 3` and `price = 45.5`, use an f-string to
print `Notebook x 3 = 136.50`.

**5. Clean up.** The text `"  python,java,go  "` has spaces around it. Remove them, split the
result into a list of languages and print the list in the form `python | java | go`.

**6. Convert and add.** The variables `a = "12"` and `b = "30"` hold text. Print their numeric
sum.

**7. Truthiness.** Without running it, predict the output of
`print(bool(""), bool(" "), bool(0.0), bool("0"))`, then check your prediction.

**8. Age next year.** The value `entered = "19"` is what `input()` would have returned. Compute
and print the age next year as an integer.

## Solutions

**1.**

```python
a = 5
b = 9
a, b = b, a
print(a, b)
```

Output: `9 5`.

**2.**

```python
first = "Grace"
last = "Hopper"
print(first[0].upper() + last[0].upper())
```

Output: `GH`.

**3.**

```python
word = "level"
reversed_word = word[::-1]
print(reversed_word.upper())
print(reversed_word == word)
```

Output: `LEVEL` then `True` ("level" is a palindrome).

**4.**

```python
item = "Notebook"
qty = 3
price = 45.5
print(f"{item} x {qty} = {qty * price:.2f}")
```

Output: `Notebook x 3 = 136.50`.

**5.**

```python
text = "  python,java,go  "
languages = text.strip().split(",")
print(" | ".join(languages))
```

Output: `python | java | go`.

**6.**

```python
a = "12"
b = "30"
print(int(a) + int(b))
```

Output: `42`. Without `int()` the `+` would join the strings into `1230`.

**7.** `False True False True`: an empty string is false; a string with a space is not empty;
`0.0` is false; the text `"0"` is not empty, so it is true.

```python
print(bool(""), bool(" "), bool(0.0), bool("0"))
```

**8.**

```python
entered = "19"
age_next_year = int(entered) + 1
print(age_next_year)
```

Output: `20`.
