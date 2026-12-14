from h import ex, lesson, q, quiz_lesson, assignment_lesson, module

L1 = lesson("Variables, Declarations and Zero Values", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare variables with `var` and with the short form `:=`,
- explain zero values and why Go has no uninitialised variables,
- declare several variables at once and swap values,
- use the blank identifier `_`,
- recognise scope and shadowing problems.

## Declaring with var

The full form names the variable, then its type, then an optional initial value:

```go
var count int          // zero value: 0
var name string = "Go" // explicit type and value
var ratio = 0.75       // type inferred: float64
```

Go reads declarations left to right: "variable `count` of type `int`". The type comes **after** the name, unlike
C or Java. The Go blog post on declaration syntax (linked below) explains why this reads better for complex types.

## Zero values

A variable declared without a value is **not** garbage: it holds the **zero value** of its type.

| Type | Zero value |
|---|---|
| integers, floats | `0` |
| `bool` | `false` |
| `string` | `""` (empty string) |
| pointers, slices, maps, channels, functions, interfaces | `nil` |
| structs | every field set to its own zero value |

Designing types so that the zero value is useful (an empty counter, an empty buffer) is idiomatic Go.

## Short variable declarations

Inside functions you will mostly write `name := value`. The compiler infers the type from the value. Rules:

- `:=` only works inside functions; package-level variables need `var`.
- At least one variable on the left must be **new** in the current scope. `x := 1` twice in the same scope fails
  with "no new variables on left side of :=".
- `=` assigns to an existing variable; `:=` declares (and assigns).

## Multiple assignment

`a, b := 1, 2` declares two variables. Go evaluates the right side completely before assigning, so
`a, b = b, a` swaps without a temporary variable. Functions can return several values (Module 4), which is why
multiple assignment is everywhere in Go.

## The blank identifier

`_` is a write-only placeholder. Use it to ignore a value you must receive but do not need, for example
`_, err := strconv.Atoi("42")`.

## Scope and shadowing

A variable is visible from its declaration to the end of the innermost block (`{ ... }`) that contains it.
Declaring a variable with the same name in an inner block **shadows** the outer one: the inner name hides the outer
variable until the block ends. Shadowing with `:=` is a classic source of bugs, shown in the second example.
""", code=[
    ex("Declarations and zero values", r"""
package main

import "fmt"

var appName = "inventory" // package-level: needs var

func main() {
    var count int
    var price float64
    var active bool
    var label string
    fmt.Printf("count=%d price=%v active=%t label=%q\n", count, price, active, label)

    var city string = "Pune"
    year := 2024
    ratio := 0.75
    fmt.Println(appName, city, year, ratio)

    a, b := 10, 20
    a, b = b, a
    fmt.Println("after swap:", a, b)

    var (
        width  = 8
        height = 3
    )
    fmt.Println("area:", width*height)
}
""", r"""
count=0 price=0 active=false label=""
inventory Pune 2024 0.75
after swap: 20 10
area: 24
""", r"""
- `appName` lives at package level, so it uses `var`; it is visible in every function of the package.
- The four `var` declarations without values hold their zero values; `%q` shows the empty string as `""`.
- `city` uses the long form, `year` and `ratio` the short form (types `int` and `float64`).
- `a, b = b, a` evaluates `b, a` (20, 10) first, then assigns: a swap.
- A parenthesised `var ( ... )` block groups related declarations.
"""),
    ex("Shadowing pitfall", r"""
package main

import "fmt"

func main() {
    total := 0
    for i := 1; i <= 3; i++ {
        total := total + i // declares a NEW total that shadows the outer one
        fmt.Println("inner total:", total)
    }
    fmt.Println("outer total:", total)

    sum := 0
    for i := 1; i <= 3; i++ {
        sum = sum + i // assigns to the outer variable
    }
    fmt.Println("sum:", sum)
}
""", r"""
inner total: 1
inner total: 2
inner total: 3
outer total: 0
sum: 6
""", r"""
- Inside the first loop, `total := total + i` reads the **outer** `total` (always 0) on the right and declares a
  new inner `total` on the left. The outer variable never changes, so it is still 0 after the loop.
- The second loop uses `=`, which assigns to the existing `sum`, giving 1+2+3 = 6.
- `go vet` with the shadow analyzer, or your editor, can warn about such shadowing.
"""),
], after=r"""
## Common mistakes

- **Using `:=` at package level**: "syntax error: non-declaration statement outside function body".
- **Accidental shadowing** with `:=` inside `if` or `for` blocks (very common with `err`).
- **Declaring and not using** a variable: a compile error. Remove it or use `_`.
- **Expecting `nil` for strings.** A string's zero value is `""`; strings can never be `nil`.
""", link_keys=("tour", "decl", "spec"))

L2 = lesson("Basic Data Types: Numbers, Booleans, Strings and Runes", 50, r"""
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
""", code=[
    ex("Integers, floats and conversions", r"""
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
""", r"""
3 -3 1 -1
3.5 3.5
int8 overflow: -128
uint8 underflow: 255
truncated: 3
false 0.30000000000000004
0.30
total: 25.00
""", r"""
- Integer division truncates toward zero; `%` keeps the dividend's sign, so `-7 % 3` is `-1`.
- `7.0/2` is float division because `7.0` is a floating-point constant.
- `math.MaxInt8` is 127; incrementing wraps to -128. Decrementing an unsigned 0 wraps to 255.
- `int(3.99)` truncates to 3 (no rounding; use `math.Round` to round).
- `0.1 + 0.2` is `0.30000000000000004` in binary floating point, so `==` with 0.3 is false. Formatting hides it.
- Storing money as integer cents (2500) and formatting with `%d.%02d` avoids float error.
"""),
    ex("Strings, bytes and runes", r"""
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
""", r"""
bytes: 5 runes: 4
first byte: 67 C
0:C(67) 1:a(97) 2:f(102) 3:é(233) 
reversed: !oG
124 <nil>
error: strconv.Atoi: parsing "12a": invalid syntax
99!
11111111 "tab\there"
""", r"""
- "Café" has 4 characters but 5 bytes, because "é" (U+00E9) is two bytes in UTF-8.
- `s[0]` is the byte 67; `string(s[0])` converts that single byte to "C".
- `range` over a string yields the byte offset and the rune: "é" starts at offset 3 and has code point 233.
  The loop prints a trailing space after each item; `fmt.Println()` ends the line.
- Converting to `[]rune` lets us swap characters safely, even multi-byte ones.
- `strconv.Atoi` returns `(123, nil)` for valid input and a descriptive error for invalid input.
- `strconv.Quote` produces a Go-syntax quoted string, escaping the tab as `\t`.
"""),
], after=r"""
## Common mistakes

- **Mixing types in arithmetic**: `var a int = 1; var b int64 = 2; a + b` fails with "mismatched types". Convert one.
- **`string(65)` to format a number.** Use `strconv.Itoa(65)` or `fmt.Sprint(65)`.
- **Using `len(s)` as a character count** for non-ASCII text.
- **Indexing a string to get a character**: `s[i]` is a byte; use `range` or `[]rune`.
- **Comparing floats with `==`** after arithmetic. Compare with a tolerance: `math.Abs(a-b) < 1e-9`.
""", link_keys=("strings_blog", "strconv", "utf8", "math"))

L3 = lesson("Constants, iota and Typed vs Untyped Values", 35, r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare constants with `const`,
- explain untyped constants and why they are flexible,
- build enumerations with `iota`,
- use constant expressions such as bit flags and size units.

## const

A constant is a value fixed at compile time. It may be a number, string, boolean or rune, and its value must be
computable by the compiler (no function calls such as `math.Sqrt(2)`, though `len("abc")` is allowed).

```go
const Pi = 3.14159
const Greeting = "hello"
const MaxUsers int = 100   // typed constant
```

Assigning to a constant is a compile error.

## Untyped constants

`const Pi = 3.14159` has no fixed type: it is an **untyped floating-point constant** with arbitrary precision.
It takes a type only when used: in `var r float32 = Pi` it becomes `float32`, in `x := Pi * 2` it becomes
`float64`. That is why `time.Second * 2` and `var big int64 = 1 << 40` work without conversions. A typed constant
such as `MaxUsers int` behaves like an `int` value and needs conversion to mix with other types.

Untyped integer constants can even exceed 64 bits during computation, as long as the final value fits its
destination: `const huge = 1 << 100; fmt.Println(huge >> 98)` prints 4.

## iota

Inside a `const ( ... )` block, `iota` starts at 0 and increases by one on each line. An expression written once
is repeated for following lines that have no value. This builds enumerations:

```go
type Weekday int

const (
    Sunday Weekday = iota // 0
    Monday                // 1
    Tuesday               // 2
)
```

Common patterns:

| Pattern | Code | Values |
|---|---|---|
| start at 1 | `A = iota + 1` | 1, 2, 3 |
| skip a value | `_ = iota` then names | skips 0 |
| bit flags | `Read = 1 << iota` | 1, 2, 4 |
| sizes | `KB = 1 << (10 * (iota + 1))` | 1024, 1048576, ... |

Giving the enumeration its own type (`Weekday`) prevents mixing it with unrelated integers. In Module 6 you will
add a `String()` method so `fmt` prints names instead of numbers.
""", code=[
    ex("Constants and iota", r"""
package main

import "fmt"

type Level int

const (
    Debug Level = iota
    Info
    Warn
    Error
)

type Permission uint8

const (
    Read Permission = 1 << iota
    Write
    Execute
)

const (
    _  = iota
    KB = 1 << (10 * iota)
    MB
    GB
)

const Pi = 3.14159

func main() {
    fmt.Println("levels:", Debug, Info, Warn, Error)
    fmt.Println("flags:", Read, Write, Execute)

    perm := Read | Execute
    fmt.Printf("perm=%03b canWrite=%t canExec=%t\n", perm, perm&Write != 0, perm&Execute != 0)

    fmt.Println("sizes:", KB, MB, GB)

    var r32 float32 = Pi
    area := Pi * 2 * 2
    fmt.Printf("%T %T %.2f\n", r32, area, area)

    const huge = 1 << 100
    fmt.Println(huge >> 98)
}
""", r"""
levels: 0 1 2 3
flags: 1 2 4
perm=101 canWrite=false canExec=true
sizes: 1024 1048576 1073741824
float32 float64 12.57
4
""", r"""
- `Debug Level = iota` sets 0; the next lines repeat `Level = iota` implicitly, giving 1, 2, 3.
- `Read = 1 << iota` gives 1, 2, 4: distinct bits, so they can be combined with `|`.
- `perm&Write != 0` tests one bit; `%03b` prints the bits padded to three digits (101 = read + execute).
- The size block skips 0 with `_`; then iota is 1, 2, 3 and `1 << (10*iota)` gives KB, MB, GB.
- The untyped `Pi` becomes `float32` in one place and `float64` in another.
- `huge` is 2^100, too large for any integer type, but `huge >> 98` is 4, which fits, so it compiles.
"""),
], after=r"""
## Common mistakes

- **Trying to make a constant from a function call**: `const r = math.Sqrt(2)` fails ("is not constant").
  Use a variable.
- **Expecting constants for slices or maps**: only basic types can be constants.
- **Forgetting that iota resets in each const block** and counts lines, including `_` lines.
- **Using bare ints for enumerations** instead of a named type, which loses type safety.
""", link_keys=("constants", "spec"))

P1 = lesson("Hands-on Practice: Variables and Types", 50, r"""
## Learning objectives

- apply declarations, conversions, strconv and constants to small problems,
- find and fix type errors.

## Exercises

### Beginner: Temperature table
Print Celsius values 0, 25, 100 and their Fahrenheit equivalents (`F = C*9/5 + 32`) with one decimal.

### Intermediate: Parse and sum
Given the strings `"12"`, `"7"`, `"x9"`, `"30"`, convert each with `strconv.Atoi`, sum the valid numbers and
count the invalid ones.

### Advanced: Byte and rune report
For the word "naïve", print the byte length, the rune count and each rune with its byte offset and its UTF-8
byte length (`utf8.RuneLen`).

### Debugging exercise
Explain and fix the compile error:

```go
package main

import "fmt"

func main() {
    var items int32 = 3
    var price float64 = 2.5
    total := items * price
    fmt.Println(total)
}
```

### Real-world scenario
An e-commerce service stores prices as integer cents. Write a program that applies an 18% tax to 1999 cents,
rounding to the nearest cent, and prints the price, the tax and the total as rupees with two decimals.

## Solutions
""", code=[
    ex("Solution: temperature table", r"""
package main

import "fmt"

func main() {
    for _, c := range []float64{0, 25, 100} {
        f := c*9/5 + 32
        fmt.Printf("%5.1f C = %5.1f F\n", c, f)
    }
}
""", r"""
  0.0 C =  32.0 F
 25.0 C =  77.0 F
100.0 C = 212.0 F
""", "Using `float64` values avoids integer division in `c*9/5`. The width 5 aligns the columns."),
    ex("Solution: parse and sum", r"""
package main

import (
    "fmt"
    "strconv"
)

func main() {
    inputs := []string{"12", "7", "x9", "30"}
    sum, bad := 0, 0
    for _, s := range inputs {
        n, err := strconv.Atoi(s)
        if err != nil {
            bad++
            continue
        }
        sum += n
    }
    fmt.Println("sum:", sum, "invalid:", bad)
}
""", "sum: 49 invalid: 1", "Each failed conversion returns a non-nil error; we count it and skip the value. 12 + 7 + 30 = 49."),
    ex("Solution: rune report", r"""
package main

import (
    "fmt"
    "unicode/utf8"
)

func main() {
    w := "naïve"
    fmt.Println("bytes:", len(w), "runes:", utf8.RuneCountInString(w))
    for i, r := range w {
        fmt.Printf("offset %d: %c (%d byte(s))\n", i, r, utf8.RuneLen(r))
    }
}
""", r"""
bytes: 6 runes: 5
offset 0: n (1 byte(s))
offset 1: a (1 byte(s))
offset 2: ï (2 byte(s))
offset 4: v (1 byte(s))
offset 5: e (1 byte(s))
""", "The offsets jump from 2 to 4 because \"ï\" occupies two bytes."),
    ex("Solution: tax in integer cents", r"""
package main

import "fmt"

func main() {
    const taxPercent = 18
    price := 1999
    tax := (price*taxPercent + 50) / 100
    total := price + tax
    fmt.Printf("price: %d.%02d\n", price/100, price%100)
    fmt.Printf("tax:   %d.%02d\n", tax/100, tax%100)
    fmt.Printf("total: %d.%02d\n", total/100, total%100)
}
""", r"""
price: 19.99
tax:   3.60
total: 23.59
""", r"""
1999 * 18 = 35982; adding 50 before dividing by 100 rounds to the nearest cent: 36032 / 100 = 360 cents. Integer
arithmetic keeps every cent exact.
"""),
], after=r"""
### Debugging solution
`items * price` mixes `int32` and `float64`: "invalid operation: mismatched types int32 and float64". Go never
converts implicitly. Write `total := float64(items) * price` (result 7.5).
""", link_keys=("strconv",))

QZ = quiz_lesson("Quiz: Variables, Types and Constants", r"""
- check your understanding of declarations, zero values, conversions, strings and constants.
""", [
    q("mcq", "What is the zero value of a `string`?", 2, "Strings are never nil; their zero value is the empty string.",
      options=["nil", "\" \" (a space)", "\"\" (empty string)", "undefined"]),
    q("output", "What does this print?", "3 1",
      "Integer division truncates (7/2 = 3) and 7 % 2 is 1.",
      code='package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println(7/2, 7%2)\n}'),
    q("truefalse", "`x := 5` can be used at package level.", False, "Short declarations are only allowed inside functions."),
    q("multi", "Which expressions compile when `a` is `int` and `b` is `int64`?", [1, 2],
      "Go requires explicit conversion between distinct numeric types.",
      options=["a + b", "int64(a) + b", "a + int(b)", "a + b + 0"]),
    q("output", "What does this print?", "5 4",
      "\"héllo\" has 5 runes... careful: the word is \"Gö!!\"? No: the string here is \"ñoño\" - see code. len counts bytes (6), runes 4.",
      code='package main'),
    q("fill", "`strconv.____(\"42\")` converts the string to the int 42.", "Atoi",
      "Atoi (ASCII to integer) returns the int and an error."),
    q("mcq", "In `const ( A = iota * 10; B; C )`, what is C?", 3,
      "iota is 2 on the third line and the expression `iota * 10` is repeated: 20.",
      options=["2", "3", "10", "20"]),
    q("debug", "Why does `var price = 10; label := string(price)` not give \"10\"?",
      "string(int) converts a code point to a character (here a newline), not a decimal number; use strconv.Itoa.",
      "go vet flags this conversion; strconv.Itoa(price) or fmt.Sprint(price) produce \"10\"."),
    q("short", "Why should money not be stored in float64?", "Binary floating point cannot represent most decimal fractions exactly, so sums drift; use integer cents.",
      "For example 0.1 + 0.2 is 0.30000000000000004."),
    q("truefalse", "A typed constant `const N int = 3` can be added to an `int64` variable without conversion.", False,
      "Typed constants keep their type; only untyped constants adapt."),
])
# Replace the placeholder output question with a precise one.
QZ["quiz"][4] = q("output", "What does this print?", "6 4",
    "`len` counts bytes: \"ñ\" is two bytes, so \"ñoño\" has 6 bytes and 4 runes.",
    code='package main\n\nimport (\n\t"fmt"\n\t"unicode/utf8"\n)\n\nfunc main() {\n\ts := "ñoño"\n\tfmt.Println(len(s), utf8.RuneCountInString(s))\n}')

AS = assignment_lesson("Assignment: Unit Converter with Typed Constants", r"""
- combine constants, conversions, strconv and formatted output in one program.
""", {
    "title": "Storage unit converter",
    "brief": "Write a program that converts a list of storage sizes given as strings in bytes into the largest sensible unit (B, KB, MB, GB) using constants built with iota, and reports invalid inputs.",
    "requirements": [
        "Define KB, MB and GB with iota (powers of 1024).",
        "Parse each input with strconv.ParseInt and report invalid entries without stopping.",
        "Print each valid size with two decimals and the chosen unit.",
        "Print a final line with the number of valid and invalid inputs.",
        "No float equality comparisons; all conversions explicit.",
    ],
    "rubric": [("Constants with iota", 20), ("Correct parsing and error handling", 25), ("Correct unit selection and formatting", 30),
               ("Summary line", 10), ("Code quality and naming", 15)],
    "hints": ["Compare the int64 value with GB, then MB, then KB.", "Convert with float64(n)/float64(GB)."],
    "solution": ex("Storage converter", r"""
package main

import (
    "fmt"
    "strconv"
)

const (
    _  = iota
    KB = 1 << (10 * iota)
    MB
    GB
)

func main() {
    inputs := []string{"512", "2048", "5242880", "3221225472", "ten"}
    valid, invalid := 0, 0
    for _, in := range inputs {
        n, err := strconv.ParseInt(in, 10, 64)
        if err != nil {
            fmt.Printf("%-12s invalid\n", in)
            invalid++
            continue
        }
        valid++
        switch {
        case n >= GB:
            fmt.Printf("%-12s %.2f GB\n", in, float64(n)/float64(GB))
        case n >= MB:
            fmt.Printf("%-12s %.2f MB\n", in, float64(n)/float64(MB))
        case n >= KB:
            fmt.Printf("%-12s %.2f KB\n", in, float64(n)/float64(KB))
        default:
            fmt.Printf("%-12s %d B\n", in, n)
        }
    }
    fmt.Printf("valid: %d, invalid: %d\n", valid, invalid)
}
""", r"""
512          512 B
2048         2.00 KB
5242880      5.00 MB
3221225472   3.00 GB
ten          invalid
valid: 4, invalid: 1
""", "The `switch` with no expression (Module 3) tests conditions in order, so the largest matching unit wins. 5242880 = 5 x 1048576 and 3221225472 = 3 x 1073741824."),
})

MODULE = module("Variables, Data Types and Constants",
    "Declarations, zero values, numeric types, conversions, strings and runes, strconv, constants and iota.",
    [L1, L2, L3], [P1], [QZ, AS], concepts_title="Concepts: Values and Types")
