## Learning objectives

By the end of this lesson you will be able to:

- write `if`, `else if` and `else` chains,
- use an `if` statement with an initialiser,
- write expression switches, tagless switches and use `fallthrough` correctly,
- choose between `if` chains and `switch`.

## if and else

```go
if score >= 90 {
    grade = "A"
} else if score >= 75 {
    grade = "B"
} else {
    grade = "C"
}
```

No parentheses around the condition; braces are **always** required, even for one statement. `else` must be on
the same line as the closing brace before it.

## if with an initialiser

`if v, err := strconv.Atoi(s); err != nil { ... } else { ... }` declares `v` and `err` only for the `if`/`else`
blocks. This keeps short-lived variables out of the surrounding scope and is idiomatic for error checks and map
lookups (`if price, ok := prices[item]; ok { ... }`).

Go style prefers the **early return**: handle the special case and return, so the main path stays unindented.

## switch

An expression switch compares a value against cases, top to bottom:

```go
switch day {
case "Sat", "Sun":
    fmt.Println("weekend")
case "Mon":
    fmt.Println("start of week")
default:
    fmt.Println("weekday")
}
```

Differences from C and Java:

- **No automatic fall-through.** Each case ends by itself; `break` is not needed.
- A case can list several values separated by commas.
- `fallthrough` explicitly continues into the next case body **without** testing its condition. It is rarely used.
- Case values do not have to be constants.
- A switch may have an initialiser: `switch n := len(s); { ... }`.

A **tagless switch** (`switch { case cond: ... }`) is a tidy replacement for a long `if-else` chain. The first
true case runs.

`break` inside a switch leaves the switch (not an enclosing loop; use a label for that, as shown in the next lesson).

#### Example: if chains and initialisers

```go
package main

import (
	"fmt"
	"strconv"
)

func grade(score int) string {
	if score < 0 || score > 100 {
		return "invalid"
	}
	if score >= 90 {
		return "A"
	} else if score >= 75 {
		return "B"
	} else if score >= 50 {
		return "C"
	}
	return "F"
}

func main() {
	for _, s := range []int{95, 80, 50, 12, 140} {
		fmt.Println(s, grade(s))
	}

	for _, in := range []string{"42", "forty"} {
		if n, err := strconv.Atoi(in); err != nil {
			fmt.Println("not a number:", in)
		} else {
			fmt.Println("double:", n*2)
		}
	}

	stock := map[string]int{"pen": 4}
	if qty, ok := stock["pen"]; ok {
		fmt.Println("pen in stock:", qty)
	}
	if _, ok := stock["ink"]; !ok {
		fmt.Println("ink not stocked")
	}
}
```

Expected output:

```text
95 A
80 B
50 C
12 F
140 invalid
double: 84
not a number: forty
pen in stock: 4
ink not stocked
```

- `grade` starts with a guard clause that returns early for invalid input.
- The `else if` chain is evaluated top to bottom; the final `return "F"` handles everything else.
- In the loop, `n` and `err` exist only inside the `if`/`else`; `err != nil` means parsing failed.
- `qty, ok := stock["pen"]` is the "comma ok" map lookup (Module 5): `ok` reports whether the key exists.

#### Example: switch forms

```go
package main

import "fmt"

func dayType(day string) string {
	switch day {
	case "Sat", "Sun":
		return "weekend"
	case "Mon", "Tue", "Wed", "Thu", "Fri":
		return "weekday"
	default:
		return "unknown"
	}
}

func bmiCategory(bmi float64) string {
	switch {
	case bmi < 18.5:
		return "underweight"
	case bmi < 25:
		return "normal"
	case bmi < 30:
		return "overweight"
	default:
		return "obese"
	}
}

func main() {
	fmt.Println(dayType("Sun"), dayType("Wed"), dayType("Holiday"))
	fmt.Println(bmiCategory(17.0), bmiCategory(22.4), bmiCategory(31))

	level := 2
	switch level {
	case 3:
		fmt.Println("  full access")
		fallthrough
	case 2:
		fmt.Println("  write access")
		fallthrough
	case 1:
		fmt.Println("  read access")
	}
}
```

Expected output:

```text
weekend weekday unknown
underweight normal obese
  write access
  read access
```

- `dayType` uses an expression switch with comma-separated case lists and a `default`.
- `bmiCategory` uses a tagless switch; the first true condition wins, so later cases can assume earlier ones failed.
- With `level` 2 the switch jumps to `case 2`, prints, then `fallthrough` runs the body of `case 1` without testing it.

## Common mistakes

- **`else` on a new line** after `}`: syntax error.
- **Adding `break` to every case** out of habit from C: harmless but noisy. Go cases never fall through.
- **Expecting `fallthrough` to test the next case.** It runs the next body unconditionally.
- **Variables from an `if` initialiser used after the `if`.** They are out of scope.
