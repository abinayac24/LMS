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

#### Example: Solution: temperature table

```go
package main

import "fmt"

func main() {
	for _, c := range []float64{0, 25, 100} {
		f := c*9/5 + 32
		fmt.Printf("%5.1f C = %5.1f F\n", c, f)
	}
}
```

Expected output:

```text
  0.0 C =  32.0 F
 25.0 C =  77.0 F
100.0 C = 212.0 F
```

Using `float64` values avoids integer division in `c*9/5`. The width 5 aligns the columns.

#### Example: Solution: parse and sum

```go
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
```

Expected output:

```text
sum: 49 invalid: 1
```

Each failed conversion returns a non-nil error; we count it and skip the value. 12 + 7 + 30 = 49.

#### Example: Solution: rune report

```go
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
```

Expected output:

```text
bytes: 6 runes: 5
offset 0: n (1 byte(s))
offset 1: a (1 byte(s))
offset 2: ï (2 byte(s))
offset 4: v (1 byte(s))
offset 5: e (1 byte(s))
```

The offsets jump from 2 to 4 because "ï" occupies two bytes.

#### Example: Solution: tax in integer cents

```go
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
```

Expected output:

```text
price: 19.99
tax:   3.60
total: 23.59
```

1999 * 18 = 35982; adding 50 before dividing by 100 rounds to the nearest cent: 36032 / 100 = 360 cents. Integer
arithmetic keeps every cent exact.

### Debugging solution
`items * price` mixes `int32` and `float64`: "invalid operation: mismatched types int32 and float64". Go never
converts implicitly. Write `total := float64(items) * price` (result 7.5).
