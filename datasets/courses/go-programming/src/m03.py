from h import ex, lesson, q, quiz_lesson, assignment_lesson, module

L1 = lesson("Operators and Expressions in Go", 35, r"""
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
""", code=[
    ex("Operators in action", r"""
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
""", r"""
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
""", r"""
- 17 / 5 is 3 and 17 % 5 is 2 (integer arithmetic).
- `2+3*4` is 14; `1<<3+1` is `(1<<3)+1` = 9 because `<<` binds like `*`.
- `x&y` keeps common bits (1000), `x|y` all bits (1110), `x^y` differing bits (0110), `x&^y` bits of x not in y (0100).
- n: 10 -> 15 -> 30 -> 30 % 7 = 2 -> 3.
- Short-circuit: the right operand is never called when the left decides the result.
- Strings compare byte by byte: "go" is a prefix of "gopher", so it is smaller.
"""),
], after=r"""
## Common mistakes

- **`j = i++`**: syntax error. Write `i++` then `j = i`.
- **Comparing different types**: `int(3) == int64(3)` is a compile error.
- **Using `^` for power.** `2^3` is XOR (1), not 8. Use `math.Pow` for floats or a loop / `1 << n` for powers of two.
- **Expecting truthiness**: `if n { }` with an `int` does not compile; write `if n != 0`.
""", link_keys=("spec",))

L2 = lesson("Conditions: if, else and switch", 40, r"""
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
""", code=[
    ex("if chains and initialisers", r"""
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
""", r"""
95 A
80 B
50 C
12 F
140 invalid
double: 84
not a number: forty
pen in stock: 4
ink not stocked
""", r"""
- `grade` starts with a guard clause that returns early for invalid input.
- The `else if` chain is evaluated top to bottom; the final `return "F"` handles everything else.
- In the loop, `n` and `err` exist only inside the `if`/`else`; `err != nil` means parsing failed.
- `qty, ok := stock["pen"]` is the "comma ok" map lookup (Module 5): `ok` reports whether the key exists.
"""),
    ex("switch forms", r"""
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
""", r"""
weekend weekday unknown
underweight normal obese
  write access
  read access
""", r"""
- `dayType` uses an expression switch with comma-separated case lists and a `default`.
- `bmiCategory` uses a tagless switch; the first true condition wins, so later cases can assume earlier ones failed.
- With `level` 2 the switch jumps to `case 2`, prints, then `fallthrough` runs the body of `case 1` without testing it.
"""),
], after=r"""
## Common mistakes

- **`else` on a new line** after `}`: syntax error.
- **Adding `break` to every case** out of habit from C: harmless but noisy. Go cases never fall through.
- **Expecting `fallthrough` to test the next case.** It runs the next body unconditionally.
- **Variables from an `if` initialiser used after the `if`.** They are out of scope.
""", link_keys=("tour", "effective"))

L3 = lesson("Loops with for, range, break, continue and Labels", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write the three forms of Go's single loop statement `for`,
- iterate with `range` over slices, strings, maps and integers,
- control loops with `break`, `continue` and labels,
- avoid common loop pitfalls.

## One loop keyword, three shapes

Go has only `for`:

```go
for i := 0; i < 5; i++ { }   // classic three-part loop
for count < 10 { }           // "while" loop: condition only
for { }                      // infinite loop: exit with break or return
```

## range

`range` iterates over collections and yields index/key and value:

| Range over | First value | Second value |
|---|---|---|
| slice or array | index | copy of element |
| string | byte offset | rune |
| map | key | value (order is random!) |
| channel | element | (none) |
| integer `n` (Go 1.22+) | 0..n-1 | (none) |

Omit what you do not need: `for i := range s`, `for _, v := range s`, or `for range 3`.

The second value is a **copy**: assigning to it does not change the slice. Use the index (`s[i] = ...`) instead.

## Loop variables in Go 1.22

Since Go 1.22, each iteration of a `for` loop has its **own** copy of the loop variable. Older Go versions shared
one variable across iterations, which caused famous bugs when goroutines or closures captured it. The module's
`go` line in `go.mod` decides which semantics apply: a module declaring `go 1.22` or later gets the new behaviour.

## break, continue and labels

`break` exits the innermost `for`, `switch` or `select`; `continue` skips to the next iteration. To break out of
an outer loop, put a **label** before it and write `break outer` or `continue outer`.

## Map iteration order is random

Go deliberately randomises map iteration order. If output must be stable, collect the keys, sort them with
`sort.Strings` (or `slices.Sort`) and range over the sorted keys. Every program in this course does this.
""", code=[
    ex("All loop forms", r"""
package main

import (
    "fmt"
    "sort"
)

func main() {
    for i := 0; i < 3; i++ {
        fmt.Print(i, " ")
    }
    fmt.Println()

    n := 1
    for n < 100 {
        n *= 3
    }
    fmt.Println("first power of 3 >= 100:", n)

    count := 0
    for {
        count++
        if count == 4 {
            break
        }
    }
    fmt.Println("count:", count)

    for i := range 3 {
        fmt.Print("r", i, " ")
    }
    fmt.Println()

    langs := []string{"Go", "Rust", "Zig"}
    for i, l := range langs {
        fmt.Printf("%d=%s ", i, l)
    }
    fmt.Println()

    ages := map[string]int{"zoe": 31, "amit": 25, "li": 40}
    keys := make([]string, 0, len(ages))
    for k := range ages {
        keys = append(keys, k)
    }
    sort.Strings(keys)
    for _, k := range keys {
        fmt.Println(k, ages[k])
    }
}
""", r"""
0 1 2 
first power of 3 >= 100: 243
count: 4
r0 r1 r2 
0=Go 1=Rust 2=Zig 
amit 25
li 40
zoe 31
""", r"""
- The classic loop prints 0 1 2 (with a trailing space).
- The condition-only loop multiplies by 3 until n reaches 243.
- The infinite loop stops with `break` when count is 4.
- `for i := range 3` (Go 1.22) ranges over the integers 0, 1, 2. `fmt.Print("r", i, " ")` adds no space between a string and a number because one operand is a string.
- Ranging over the map would give a random order, so the keys are sorted first.
"""),
    ex("break, continue and labels", r"""
package main

import "fmt"

func main() {
    for i := 1; i <= 10; i++ {
        if i%2 == 0 {
            continue
        }
        if i > 7 {
            break
        }
        fmt.Print(i, " ")
    }
    fmt.Println()

    grid := [][]int{{1, 2, 3}, {4, -1, 6}, {7, 8, 9}}
search:
    for r, row := range grid {
        for c, v := range row {
            if v < 0 {
                fmt.Printf("negative at row %d col %d\n", r, c)
                break search
            }
        }
    }

    nums := []int{1, 2, 3}
    for _, v := range nums {
        v *= 10
    }
    fmt.Println("unchanged:", nums)
    for i := range nums {
        nums[i] *= 10
    }
    fmt.Println("changed:", nums)
}
""", r"""
1 3 5 7 
negative at row 1 col 1
unchanged: [1 2 3]
changed: [10 20 30]
""", r"""
- Even numbers are skipped with `continue`; the loop stops at 9 because of `break` (9 > 7).
- `break search` leaves **both** loops; a plain `break` would only leave the inner loop.
- `v` is a copy, so multiplying it changes nothing; indexing `nums[i]` modifies the slice.
"""),
], after=r"""
## Common mistakes

- **Writing `while`**: it does not exist. Use `for condition { }`.
- **Modifying the range value copy** and expecting the slice to change.
- **Relying on map order** in output or tests.
- **Off-by-one**: `i <= len(s)` indexes past the end and panics with "index out of range".
- **Plain `break` inside a `switch` inside a loop**: it only leaves the switch. Use a label.
""", link_keys=("tour", "go122"))

P1 = lesson("Hands-on Practice: Control Flow", 50, r"""
## Learning objectives

- combine conditions and loops to solve classic problems,
- debug loop logic.

## Exercises

### Beginner: FizzBuzz 1-15
Print 1 to 15, but "Fizz" for multiples of 3, "Buzz" for multiples of 5 and "FizzBuzz" for both. Use a tagless switch.

### Intermediate: Primes below 30
Print all prime numbers below 30 using nested loops and `continue` with a label.

### Advanced: Collatz lengths
For starting values 1 to 10, compute the number of steps the Collatz sequence takes to reach 1
(n even: n/2; n odd: 3n+1) and print the value with the longest sequence.

### Debugging exercise
This loop should print the sum of the even numbers from 2 to 10 (30) but prints 0. Why?

```go
sum := 0
for i := 2; i <= 10; i += 2 {
    sum := sum + i
    _ = sum
}
fmt.Println(sum)
```

### Real-world scenario: retry with backoff plan
A client retries a failing request at most 5 times; the wait doubles from 100 ms and is capped at 1000 ms.
Print the planned wait for each attempt (no real sleeping needed).

## Solutions
""", code=[
    ex("Solution: FizzBuzz", r"""
package main

import "fmt"

func main() {
    for i := 1; i <= 15; i++ {
        switch {
        case i%15 == 0:
            fmt.Println("FizzBuzz")
        case i%3 == 0:
            fmt.Println("Fizz")
        case i%5 == 0:
            fmt.Println("Buzz")
        default:
            fmt.Println(i)
        }
    }
}
""", "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz",
       "The `i%15` case must come first; otherwise 15 would match `i%3 == 0` and print Fizz."),
    ex("Solution: primes with a labelled continue", r"""
package main

import "fmt"

func main() {
next:
    for n := 2; n < 30; n++ {
        for d := 2; d*d <= n; d++ {
            if n%d == 0 {
                continue next
            }
        }
        fmt.Print(n, " ")
    }
    fmt.Println()
}
""", "2 3 5 7 11 13 17 19 23 29 ", "`continue next` abandons the divisor loop and moves on to the next candidate as soon as a divisor is found. Only divisors up to the square root are tested."),
    ex("Solution: Collatz lengths", r"""
package main

import "fmt"

func main() {
    best, bestSteps := 0, -1
    for start := 1; start <= 10; start++ {
        n, steps := start, 0
        for n != 1 {
            if n%2 == 0 {
                n /= 2
            } else {
                n = 3*n + 1
            }
            steps++
        }
        fmt.Printf("%2d: %2d steps\n", start, steps)
        if steps > bestSteps {
            best, bestSteps = start, steps
        }
    }
    fmt.Println("longest:", best, "with", bestSteps, "steps")
}
""", r"""
 1:  0 steps
 2:  1 steps
 3:  7 steps
 4:  2 steps
 5:  5 steps
 6:  8 steps
 7: 16 steps
 8:  3 steps
 9: 19 steps
10:  6 steps
longest: 9 with 19 steps
""", "A condition-only loop runs until n reaches 1; the outer loop tracks the best start value."),
    ex("Solution: retry backoff plan", r"""
package main

import "fmt"

func main() {
    const maxAttempts = 5
    wait := 100
    for attempt := 1; attempt <= maxAttempts; attempt++ {
        fmt.Printf("attempt %d: wait %d ms\n", attempt, wait)
        wait *= 2
        if wait > 1000 {
            wait = 1000
        }
    }
}
""", r"""
attempt 1: wait 100 ms
attempt 2: wait 200 ms
attempt 3: wait 400 ms
attempt 4: wait 800 ms
attempt 5: wait 1000 ms
""", "Doubling 800 gives 1600, which the cap reduces to 1000. Real clients also add random jitter."),
], after=r"""
### Debugging solution
`sum := sum + i` declares a **new** `sum` inside the loop body that shadows the outer one; the outer `sum` never
changes. Replace `:=` with `=` (and remove `_ = sum`): `sum += i`.
""")

QZ = quiz_lesson("Quiz: Operators and Control Flow", r"""
- check operators, precedence, if/switch and loops.
""", [
    q("output", "What does this print?", "9",
      "`<<` has the same precedence as `*`, so `1<<3 + 1` is 8 + 1.",
      code='package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println(1<<3 + 1)\n}'),
    q("truefalse", "Go switch cases fall through to the next case unless you write break.", False,
      "Go cases never fall through implicitly; `fallthrough` must be explicit."),
    q("mcq", "Which is Go's equivalent of a while loop?", 1, "`for cond { }` is the while form.",
      options=["while cond { }", "for cond { }", "loop cond { }", "do { } while cond"]),
    q("multi", "Which statements are valid Go?", [0, 3], "`i++` is a statement; it cannot be used as an expression, and `++i` does not exist.",
      options=["i++", "j = i++", "++i", "i += 1"]),
    q("output", "What does this print?", "1 3 ",
      "continue skips even values; break stops at 5 before printing it.",
      code='package main\n\nimport "fmt"\n\nfunc main() {\n\tfor i := 1; i < 10; i++ {\n\t\tif i%2 == 0 {\n\t\t\tcontinue\n\t\t}\n\t\tif i == 5 {\n\t\t\tbreak\n\t\t}\n\t\tfmt.Print(i, " ")\n\t}\n}'),
    q("fill", "To leave an outer loop from inside an inner loop, put a ____ before the outer loop and write `break name`.", "label",
      "Labels name a statement so break/continue can target it."),
    q("debug", "This program sometimes prints keys in a different order each run. Why, and how do you fix it?",
      "Map iteration order is randomised; collect the keys, sort them, then range over the sorted slice.",
      "Go randomises map order on purpose so code does not depend on it.",
      code='m := map[string]int{"a": 1, "b": 2, "c": 3}\nfor k, v := range m {\n\tfmt.Println(k, v)\n}'),
    q("mcq", "What does `fallthrough` do?", 2, "It transfers control to the next case's body without evaluating that case's expression.",
      options=["Re-evaluates the switch value", "Exits the switch", "Runs the next case body unconditionally", "Jumps to default"]),
    q("short", "Why is `i < len(s) && s[i] == 'x'` safe even when i equals len(s)?",
      "Short-circuit evaluation: if the left side is false the right side (the indexing) is never evaluated.",
      "&& only evaluates its right operand when the left is true."),
    q("truefalse", "In Go 1.22 modules, each loop iteration gets its own copy of the loop variable.", True,
      "This change fixed the classic closure-capture bug."),
])

AS = assignment_lesson("Assignment: Grade Report Generator", r"""
- apply conditions, switch and loops to process a class result list.
""", {
    "title": "Grade report generator",
    "brief": "Process a fixed list of student names and scores. Print each student's letter grade, then a summary with the class average, the highest and lowest scores, and how many students received each grade (in the order A, B, C, D, F).",
    "requirements": [
        "Store names and scores in two parallel slices (or one slice of structs if you have read ahead).",
        "Grade with a tagless switch: A >= 90, B >= 80, C >= 70, D >= 60, otherwise F.",
        "Compute average (two decimals), highest and lowest with their student names.",
        "Print grade counts in the fixed order A, B, C, D, F (not map order).",
        "Skip and report any score outside 0-100 without counting it.",
    ],
    "rubric": [("Correct grading logic", 25), ("Correct statistics", 25), ("Invalid score handling", 15),
               ("Deterministic, well-formatted output", 20), ("Code clarity", 15)],
    "hints": ["Initialise min/max from the first valid score, or use a flag.", "Keep a `[]string{\"A\",\"B\",\"C\",\"D\",\"F\"}` for printing order."],
    "solution": ex("Grade report", r"""
package main

import "fmt"

func letter(score int) string {
    switch {
    case score >= 90:
        return "A"
    case score >= 80:
        return "B"
    case score >= 70:
        return "C"
    case score >= 60:
        return "D"
    default:
        return "F"
    }
}

func main() {
    names := []string{"Asha", "Ben", "Chen", "Dina", "Eli", "Fay"}
    scores := []int{91, 78, 105, 64, 85, 42}

    counts := map[string]int{}
    total, valid := 0, 0
    hiName, loName := "", ""
    hi, lo := -1, 101
    for i, s := range scores {
        if s < 0 || s > 100 {
            fmt.Printf("%-5s invalid score %d skipped\n", names[i], s)
            continue
        }
        g := letter(s)
        counts[g]++
        fmt.Printf("%-5s %3d %s\n", names[i], s, g)
        total += s
        valid++
        if s > hi {
            hi, hiName = s, names[i]
        }
        if s < lo {
            lo, loName = s, names[i]
        }
    }
    fmt.Printf("average: %.2f\n", float64(total)/float64(valid))
    fmt.Printf("highest: %s %d, lowest: %s %d\n", hiName, hi, loName, lo)
    for _, g := range []string{"A", "B", "C", "D", "F"} {
        fmt.Printf("%s:%d ", g, counts[g])
    }
    fmt.Println()
}
""", r"""
Asha   91 A
Ben    78 C
Chen  invalid score 105 skipped
Dina   64 D
Eli    85 B
Fay    42 F
average: 72.00
highest: Asha 91, lowest: Fay 42
A:1 B:1 C:1 D:1 F:1 
""", "Valid scores: 91+78+64+85+42 = 360, 360/5 = 72.00. A missing map key reads as 0, so `counts[g]++` needs no initialisation, and printing iterates over a fixed slice of grades, not the map."),
})

MODULE = module("Operators, Conditions and Loops",
    "Operators and precedence, if/else, switch, the for loop in all its forms, range, break/continue and labels.",
    [L1, L2, L3], [P1], [QZ, AS], concepts_title="Concepts: Control Flow")
