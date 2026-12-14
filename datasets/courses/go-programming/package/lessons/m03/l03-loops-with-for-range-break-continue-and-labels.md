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

#### Example: All loop forms

```go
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
```

Expected output:

```text
0 1 2 
first power of 3 >= 100: 243
count: 4
r0 r1 r2 
0=Go 1=Rust 2=Zig 
amit 25
li 40
zoe 31
```

- The classic loop prints 0 1 2 (with a trailing space).
- The condition-only loop multiplies by 3 until n reaches 243.
- The infinite loop stops with `break` when count is 4.
- `for i := range 3` (Go 1.22) ranges over the integers 0, 1, 2. `fmt.Print("r", i, " ")` adds no space between a string and a number because one operand is a string.
- Ranging over the map would give a random order, so the keys are sorted first.

#### Example: break, continue and labels

```go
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
```

Expected output:

```text
1 3 5 7 
negative at row 1 col 1
unchanged: [1 2 3]
changed: [10 20 30]
```

- Even numbers are skipped with `continue`; the loop stops at 9 because of `break` (9 > 7).
- `break search` leaves **both** loops; a plain `break` would only leave the inner loop.
- `v` is a copy, so multiplying it changes nothing; indexing `nums[i]` modifies the slice.

## Common mistakes

- **Writing `while`**: it does not exist. Use `for condition { }`.
- **Modifying the range value copy** and expecting the slice to change.
- **Relying on map order** in output or tests.
- **Off-by-one**: `i <= len(s)` indexes past the end and panics with "index out of range".
- **Plain `break` inside a `switch` inside a loop**: it only leaves the switch. Use a label.
