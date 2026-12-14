## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, comparison, logical, bitwise and assignment operators,
- explain operator precedence in Go,
- explain short-circuit evaluation,
- recognise that `++` and `--` are statements, not expressions.

## Operator overview

| Category | Operators | Notes |
|---|---|---|
| Arithmetic | `+ - * / %` | `+` also concatenates strings; `%` only for integers |
| Comparison | `== != < <= > >=` | result is `bool`; operands must have the same type |
| Logical | `&& \|\| !` | operands must be `bool`; `&&` and `\|\|` short-circuit |
| Bitwise | `& \| ^ &^ << >>` | `&^` is "AND NOT" (bit clear); unary `^x` is bitwise NOT |
| Assignment | `= += -= *= /= %= <<= >>= &= \|= ^= &^=` | |
| Increment | `x++ x--` | statements only |
| Address / pointer | `& *` | Module 8 |
| Channel receive | `<-` | Module 11 |

## Precedence

Go has only five precedence levels for binary operators, highest first:

1. `*  /  %  <<  >>  &  &^`
2. `+  -  |  ^`
3. `==  !=  <  <=  >  >=`
4. `&&`
5. `||`

Operators on the same level evaluate left to right. Note that `<<` and `&` bind as tightly as `*`, which differs
from C. When in doubt, add parentheses: readability matters more than brevity, and `gofmt` even uses spacing to
show grouping (`a*b + c`).

## Short-circuit evaluation

`a && b` evaluates `b` only if `a` is true; `a || b` evaluates `b` only if `a` is false. This lets you guard an
expression: `i < len(s) && s[i] == 'x'` never indexes out of range.

## Increment and decrement are statements

`i++` is a complete statement. You cannot write `j = i++` or `f(i++)`, and there is no prefix form `++i`. This
removes a whole family of confusing C expressions.

## Bit operations in practice

Bit operations appear in permissions, flags, hashing and network protocols. `x & 1` tests if a number is odd,
`x << n` multiplies by 2^n, and `flags &^ Write` clears a flag.

#### Example: Operators in action

```go
package main

import "fmt"

func check(label string, result bool) bool {
	fmt.Println("  evaluated", label)
	return result
}

func main() {
	a, b := 17, 5
	fmt.Println(a+b, a-b, a*b, a/b, a%b)
	fmt.Println(2+3*4, (2+3)*4, 1<<3+1)

	fmt.Println(a > b, a == b, a != b && b > 0)

	x := 12 // 1100
	y := 10 // 1010
	fmt.Printf("%04b %04b %04b %04b\n", x&y, x|y, x^y, x&^y)

	n := 10
	n += 5
	n *= 2
	n %= 7
	n++
	fmt.Println("n =", n)

	fmt.Println("AND with false first:")
	fmt.Println(check("left", false) && check("right", true))
	fmt.Println("OR with true first:")
	fmt.Println(check("left", true) || check("right", false))

	s := "go"
	fmt.Println(s+"lang", "go" < "gopher")
}
```

Expected output:

```text
22 12 85 3 2
14 20 9
true false true
1000 1110 0110 0100
n = 3
AND with false first:
  evaluated left
false
OR with true first:
  evaluated left
true
golang true
```

- 17 / 5 is 3 and 17 % 5 is 2 (integer arithmetic).
- `2+3*4` is 14; `1<<3+1` is `(1<<3)+1` = 9 because `<<` binds like `*`.
- `x&y` keeps common bits (1000), `x|y` all bits (1110), `x^y` differing bits (0110), `x&^y` bits of x not in y (0100).
- n: 10 -> 15 -> 30 -> 30 % 7 = 2 -> 3.
- Short-circuit: the right operand is never called when the left decides the result.
- Strings compare byte by byte: "go" is a prefix of "gopher", so it is smaller.

## Common mistakes

- **`j = i++`**: syntax error. Write `i++` then `j = i`.
- **Comparing different types**: `int(3) == int64(3)` is a compile error.
- **Using `^` for power.** `2^3` is XOR (1), not 8. Use `math.Pow` for floats or a loop / `1 << n` for powers of two.
- **Expecting truthiness**: `if n { }` with an `int` does not compile; write `if n != 0`.
