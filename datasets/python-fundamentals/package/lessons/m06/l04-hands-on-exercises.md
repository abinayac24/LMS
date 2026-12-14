## Exercises

**1. is_even.** Write `is_even(n)` that returns `True` for even numbers. Test it with 10 and 7.

**2. Rectangle.** Write `rectangle(width, height=1)` that returns the area. Print
`rectangle(4, 5)` and `rectangle(6)`.

**3. Min and max.** Write `stats(numbers)` returning the smallest, largest and average of a
list. Print the three values for `[4, 8, 15, 16, 23, 42]`.

**4. Total with extras.** Write `total_price(*prices, tax=0)` that returns the sum of all prices
plus tax as a fraction (for example `tax=0.1` adds 10 percent). Print
`total_price(100, 50, tax=0.1)`.

**5. Titles.** Write `fix_name(name)` that returns the name stripped and in title case.
Print `fix_name("  mEENA kumar ")`.

**6. Count words.** Write `word_count(text)` that returns the number of words in a sentence
and test it on `"to be or not to be"`.

**7. Sort by length.** Sort `["pear", "fig", "banana", "kiwi"]` by word length using `sorted`
and a lambda.

**8. Recursion.** Write a recursive `power_of_two(n)` that returns `2` raised to `n` for
`n >= 0` (without using `**`).

## Solutions

**1.**

```python
def is_even(n):
    return n % 2 == 0


print(is_even(10), is_even(7))
```

Output: `True False`.

**2.**

```python
def rectangle(width, height=1):
    return width * height


print(rectangle(4, 5))
print(rectangle(6))
```

Output: `20` then `6`.

**3.**

```python
def stats(numbers):
    return min(numbers), max(numbers), sum(numbers) / len(numbers)


low, high, mean = stats([4, 8, 15, 16, 23, 42])
print(low, high, mean)
```

Output: `4 42 18.0`.

**4.**

```python
def total_price(*prices, tax=0):
    return sum(prices) * (1 + tax)


print(round(total_price(100, 50, tax=0.1), 2))
```

Output: `165.0`.

**5.**

```python
def fix_name(name):
    return name.strip().title()


print(fix_name("  mEENA kumar "))
```

Output: `Meena Kumar`.

**6.**

```python
def word_count(text):
    return len(text.split())


print(word_count("to be or not to be"))
```

Output: `6`.

**7.**

```python
words = ["pear", "fig", "banana", "kiwi"]
print(sorted(words, key=lambda w: len(w)))
```

Output: `['fig', 'pear', 'kiwi', 'banana']`. The sort is stable, so `pear` stays before `kiwi`.

**8.**

```python
def power_of_two(n):
    if n == 0:
        return 1
    return 2 * power_of_two(n - 1)


print(power_of_two(10))
```

Output: `1024`.
