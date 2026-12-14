## Learning objectives

By the end of this lesson you will be able to:

- choose between Go's integer and floating-point types,
- explain integer overflow and integer division,
- convert between types explicitly and with `strconv`,
- explain how strings, bytes and runes relate (UTF-8),
- iterate over a string by runes.

## Numeric types

| Type | Size | Range / notes |
|---|---|---|
| `int`, `uint` | 64 bits on 64-bit systems | default integer type; use `int` unless you have a reason not to |
| `int8`, `int16`, `int32`, `int64` | fixed | `int8`: -128..127 |
| `uint8` (`byte`), `uint16`, `uint32`, `uint64` | fixed | unsigned, never negative |
| `float32`, `float64` | 32 / 64 bits | `float64` is the default for decimal literals |
| `complex64`, `complex128` | | complex numbers (rare) |

Integer arithmetic **wraps around** on overflow: adding 1 to the largest `int8` gives -128. There is no exception.
Dividing two integers truncates toward zero: `7 / 2` is `3`, `-7 / 2` is `-3`, and `%` gives the remainder
with the sign of the dividend. Integer division by a constant zero is a compile error; by a zero variable it is a
runtime panic.

Floating-point numbers follow IEEE 754, so `0.1 + 0.2` is not exactly `0.3`. Never compare money with floats;
store cents as integers.

## No implicit conversions

Go never converts between numeric types silently, even from `int32` to `int64`. You write `T(x)`:

```go
var small int32 = 40
var big int64 = int64(small) + 2
avg := float64(total) / float64(n)
```

Converting a float to an integer **truncates** the fraction. Converting an integer to `string` with `string(65)`
does **not** give "65" but the character with code 65 ("A"), so `go vet` warns about it; use `strconv.Itoa`.

## Booleans

`bool` has the values `true` and `false`. Unlike C, numbers are not booleans: `if 1 { }` does not compile.

## Strings, bytes and runes

A Go `string` is an immutable sequence of **bytes**, conventionally UTF-8 text. `len(s)` counts bytes, not
characters. A **rune** (`rune` is an alias for `int32`) is a Unicode code point. ASCII letters take one byte, but
"é" takes two and many emoji four.

- `s[i]` gives the i-th **byte** (type `byte`).
- `for i, r := range s` walks the string **rune by rune**; `i` is the byte offset where each rune starts.
- `utf8.RuneCountInString(s)` counts runes.
- `[]rune(s)` converts to a slice of runes, useful for reversing text.

Strings are immutable: `s[0] = 'h'` does not compile. Build new strings with `+`, `fmt.Sprintf` or
`strings.Builder` (faster in loops).

## strconv: text to numbers and back

| Function | Example | Result |
|---|---|---|
| `strconv.Itoa(42)` | int to string | `"42"` |
| `strconv.Atoi("42")` | string to int | `42, nil` |
| `strconv.ParseFloat("2.5", 64)` | string to float64 | `2.5, nil` |
| `strconv.ParseBool("true")` | string to bool | `true, nil` |
| `strconv.FormatInt(255, 2)` | int64 in base 2 | `"11111111"` |

Parsing functions return an **error** as a second value when the input is invalid; Module 9 covers errors.

#### Example: Integers, floats and conversions

```go
package main

import (
	"fmt"
	"math"
)

func main() {
	fmt.Println(7/2, -7/2, 7%3, -7%3)
	fmt.Println(7.0/2, float64(7)/2)

	var small int8 = math.MaxInt8
	small++
	fmt.Println("int8 overflow:", small)

	var u uint8 = 0
	u--
	fmt.Println("uint8 underflow:", u)

	f := 3.99
	fmt.Println("truncated:", int(f))

	a := 0.1
	b := 0.2
	fmt.Println(a+b == 0.3, a+b)
	fmt.Printf("%.2f\n", a+b)

	cents := 1999 + 501
	fmt.Printf("total: %d.%02d\n", cents/100, cents%100)
}
```

Expected output:

```text
3 -3 1 -1
3.5 3.5
int8 overflow: -128
uint8 underflow: 255
truncated: 3
false 0.30000000000000004
0.30
total: 25.00
```

- Integer division truncates toward zero; `%` keeps the dividend's sign, so `-7 % 3` is `-1`.
- `7.0/2` is float division because `7.0` is a floating-point constant.
- `math.MaxInt8` is 127; incrementing wraps to -128. Decrementing an unsigned 0 wraps to 255.
- `int(3.99)` truncates to 3 (no rounding; use `math.Round` to round).
- `0.1 + 0.2` is `0.30000000000000004` in binary floating point, so `==` with 0.3 is false. Formatting hides it.
- Storing money as integer cents (2500) and formatting with `%d.%02d` avoids float error.

#### Example: Strings, bytes and runes

```go
package main

import (
	"fmt"
	"strconv"
	"unicode/utf8"
)

func main() {
	s := "Café"
	fmt.Println("bytes:", len(s), "runes:", utf8.RuneCountInString(s))
	fmt.Println("first byte:", s[0], string(s[0]))

	for i, r := range s {
		fmt.Printf("%d:%c(%d) ", i, r, r)
	}
	fmt.Println()

	runes := []rune("Go!")
	for i, j := 0, len(runes)-1; i < j; i, j = i+1, j-1 {
		runes[i], runes[j] = runes[j], runes[i]
	}
	fmt.Println("reversed:", string(runes))

	n, err := strconv.Atoi("123")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("12a")
	fmt.Println("error:", err)
	fmt.Println(strconv.Itoa(99) + "!")
	fmt.Println(strconv.FormatInt(255, 2), strconv.Quote("tab\there"))
}
```

Expected output:

```text
bytes: 5 runes: 4
first byte: 67 C
0:C(67) 1:a(97) 2:f(102) 3:é(233) 
reversed: !oG
124 <nil>
error: strconv.Atoi: parsing "12a": invalid syntax
99!
11111111 "tab\there"
```

- "Café" has 4 characters but 5 bytes, because "é" (U+00E9) is two bytes in UTF-8.
- `s[0]` is the byte 67; `string(s[0])` converts that single byte to "C".
- `range` over a string yields the byte offset and the rune: "é" starts at offset 3 and has code point 233.
  The loop prints a trailing space after each item; `fmt.Println()` ends the line.
- Converting to `[]rune` lets us swap characters safely, even multi-byte ones.
- `strconv.Atoi` returns `(123, nil)` for valid input and a descriptive error for invalid input.
- `strconv.Quote` produces a Go-syntax quoted string, escaping the tab as `\t`.

## Common mistakes

- **Mixing types in arithmetic**: `var a int = 1; var b int64 = 2; a + b` fails with "mismatched types". Convert one.
- **`string(65)` to format a number.** Use `strconv.Itoa(65)` or `fmt.Sprint(65)`.
- **Using `len(s)` as a character count** for non-ASCII text.
- **Indexing a string to get a character**: `s[i]` is a byte; use `range` or `[]rune`.
- **Comparing floats with `==`** after arithmetic. Compare with a tolerance: `math.Abs(a-b) < 1e-9`.
