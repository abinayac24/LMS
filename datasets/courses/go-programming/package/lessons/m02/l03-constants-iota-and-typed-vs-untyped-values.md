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

#### Example: Constants and iota

```go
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
```

Expected output:

```text
levels: 0 1 2 3
flags: 1 2 4
perm=101 canWrite=false canExec=true
sizes: 1024 1048576 1073741824
float32 float64 12.57
4
```

- `Debug Level = iota` sets 0; the next lines repeat `Level = iota` implicitly, giving 1, 2, 3.
- `Read = 1 << iota` gives 1, 2, 4: distinct bits, so they can be combined with `|`.
- `perm&Write != 0` tests one bit; `%03b` prints the bits padded to three digits (101 = read + execute).
- The size block skips 0 with `_`; then iota is 1, 2, 3 and `1 << (10*iota)` gives KB, MB, GB.
- The untyped `Pi` becomes `float32` in one place and `float64` in another.
- `huge` is 2^100, too large for any integer type, but `huge >> 98` is 4, which fits, so it compiles.

## Common mistakes

- **Trying to make a constant from a function call**: `const r = math.Sqrt(2)` fails ("is not constant").
  Use a variable.
- **Expecting constants for slices or maps**: only basic types can be constants.
- **Forgetting that iota resets in each const block** and counts lines, including `_` lines.
- **Using bare ints for enumerations** instead of a named type, which loses type safety.
