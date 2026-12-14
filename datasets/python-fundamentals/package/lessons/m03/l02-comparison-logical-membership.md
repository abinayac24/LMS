## Learning objectives

- compare values with `==`, `!=`, `<`, `>`, `<=` and `>=`,
- combine conditions with `and`, `or` and `not`,
- use `in`, `not in` and the identity operator `is` correctly.

## Comparison operators

Comparison operators return a boolean:

```python
a = 12
b = 20
print(a == b, a != b)
print(a < b, a > b)
print(a <= 12, b >= 21)
```

Output:

```text
False True
True False
True False
```

Be careful: `=` assigns, `==` compares. Writing `if a = 5:` is a syntax error.

Python lets you **chain** comparisons, which reads like mathematics:

```python
age = 25
print(18 <= age < 30)
print(1 < 5 < 3)
```

Output:

```text
True
False
```

Strings compare alphabetically by character code, so `"apple" < "banana"` is `True`, and
upper-case letters sort before lower-case: `"Z" < "a"` is `True`.

## Logical operators

| Operator | Meaning |
|----------|---------|
| `and` | true only if both sides are true |
| `or` | true if at least one side is true |
| `not` | reverses true and false |

```python
age = 20
has_id = True
print(age >= 18 and has_id)
print(age < 18 or has_id)
print(not has_id)
```

Output:

```text
True
True
False
```

Precedence among them: `not`, then `and`, then `or`. Use parentheses to be explicit:
`(a or b) and c`.

### Short-circuit evaluation

`and` and `or` stop as soon as the answer is known, and they return one of their operands, not
always a pure `True` or `False`:

```python
print(0 and 5)
print(3 and 5)
print("" or "default")
print("name" or "default")

values = []
print(len(values) > 0 and values[0] > 10)
```

Output:

```text
0
5
default
name
False
```

The last line is safe because `values[0]` is never evaluated when the list is empty. Programmers
often use `x or default` to supply a fallback for an empty value.

## Membership operators

`in` and `not in` test whether a value is inside a string or a collection:

```python
print("py" in "python")
print("z" not in "python")
print(3 in [1, 2, 3])
print("b" in {"a": 1, "b": 2})
```

Output:

```text
True
True
True
True
```

For a dictionary, `in` tests the **keys**.

## Identity: `is` versus `==`

`==` asks "do these have the same value?". `is` asks "are these the very same object?".

```python
x = [1, 2]
y = [1, 2]
z = x
print(x == y, x is y, x is z)

value = None
print(value is None)
```

Output:

```text
True False True
True
```

Use `is` (and `is not`) almost only for `None`: `if value is None:`.

## Summary

- Comparisons return booleans and can be chained: `0 < x < 10`.
- `and`, `or` and `not` combine conditions; `and`/`or` short-circuit and return an operand.
- `in` checks membership; `is` checks identity and is mainly for `None`.
- Use parentheses to make mixed conditions unambiguous.
