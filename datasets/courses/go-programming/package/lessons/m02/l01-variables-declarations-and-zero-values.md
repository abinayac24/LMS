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

#### Example: Declarations and zero values

```go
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
```

Expected output:

```text
count=0 price=0 active=false label=""
inventory Pune 2024 0.75
after swap: 20 10
area: 24
```

- `appName` lives at package level, so it uses `var`; it is visible in every function of the package.
- The four `var` declarations without values hold their zero values; `%q` shows the empty string as `""`.
- `city` uses the long form, `year` and `ratio` the short form (types `int` and `float64`).
- `a, b = b, a` evaluates `b, a` (20, 10) first, then assigns: a swap.
- A parenthesised `var ( ... )` block groups related declarations.

#### Example: Shadowing pitfall

```go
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
```

Expected output:

```text
inner total: 1
inner total: 2
inner total: 3
outer total: 0
sum: 6
```

- Inside the first loop, `total := total + i` reads the **outer** `total` (always 0) on the right and declares a
  new inner `total` on the left. The outer variable never changes, so it is still 0 after the loop.
- The second loop uses `=`, which assigns to the existing `sum`, giving 1+2+3 = 6.
- `go vet` with the shadow analyzer, or your editor, can warn about such shadowing.

## Common mistakes

- **Using `:=` at package level**: "syntax error: non-declaration statement outside function body".
- **Accidental shadowing** with `:=` inside `if` or `for` blocks (very common with `err`).
- **Declaring and not using** a variable: a compile error. Remove it or use `_`.
- **Expecting `nil` for strings.** A string's zero value is `""`; strings can never be `nil`.
