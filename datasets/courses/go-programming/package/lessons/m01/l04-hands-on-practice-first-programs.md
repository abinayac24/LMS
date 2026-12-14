## Learning objectives

- practise creating modules and running programs,
- use Println and Printf verbs confidently,
- read and fix the most common beginner compiler errors.

## Exercises

### Beginner 1: Business card
Print a three-line business card with your name, role and email, each on its own line, using `fmt.Println`.

### Beginner 2: Aligned table
Use `fmt.Printf` with widths to print this aligned table of three products (name left-aligned in 10 columns,
price right-aligned in 8 columns with two decimals):

```text
Pen           1.50
Notebook      3.25
Backpack     24.99
```

### Intermediate: Receipt totals
Print the same three products, then a line `Total` with the sum of the prices, aligned in the same columns.

### Advanced: Build and cross-compile
Build the receipt program into an executable with `go build -o receipt`. Then build a Linux binary from any
operating system by setting environment variables: `GOOS=linux GOARCH=amd64 go build -o receipt-linux`
(PowerShell: `$env:GOOS="linux"; $env:GOARCH="amd64"; go build -o receipt-linux`). Explain in one sentence why
you cannot run `receipt-linux` directly on Windows.

### Debugging exercise
This program does not compile. Find the three errors before reading the solution.

```go
package main

import (
    "fmt"
    "os"
)

func main()
{
    message := 'Welcome'
    fmt.Println("Hello")
}
```

### Real-world scenario
Your team lead asks for a tiny tool that prints a deployment banner: service name, version and environment in a
box of `=` characters. Write it with constants for the three values (you will learn `const` properly in Module 2;
for now `name := "orders"` is fine).

## Solutions

#### Example: Solution: aligned receipt with total

```go
package main

import "fmt"

func main() {
	fmt.Printf("%-10s%8.2f\n", "Pen", 1.50)
	fmt.Printf("%-10s%8.2f\n", "Notebook", 3.25)
	fmt.Printf("%-10s%8.2f\n", "Backpack", 24.99)
	total := 1.50 + 3.25 + 24.99
	fmt.Printf("%-10s%8.2f\n", "Total", total)
}
```

Expected output:

```text
Pen           1.50
Notebook      3.25
Backpack     24.99
Total        29.74
```

`%-10s` pads the name on the right to 10 characters and `%8.2f` right-aligns the price in 8 characters with two
decimals, so every line has the same width. The total is computed with floating-point arithmetic; Module 2 explains
why money is often stored as integer cents in real systems.

#### Example: Solution: deployment banner

```go
package main

import "fmt"

func main() {
	service := "orders"
	version := "1.4.2"
	env := "staging"

	line := "=============================="
	fmt.Println(line)
	fmt.Printf("= %-26s =\n", "service: "+service)
	fmt.Printf("= %-26s =\n", "version: "+version)
	fmt.Printf("= %-26s =\n", "env:     "+env)
	fmt.Println(line)
}
```

Expected output:

```text
==============================
= service: orders            =
= version: 1.4.2             =
= env:     staging           =
==============================
```

The box is 30 characters wide: `= ` (2) + 26 padded characters + ` =` (2). The `+` operator concatenates strings
before formatting.

### Debugging solution

1. The `{` after `func main()` must be on the same line; otherwise Go inserts a semicolon and reports
   "syntax error: unexpected semicolon or newline before {".
2. `'Welcome'` is not a valid rune literal (more than one character). Use `"Welcome"`.
3. `os` is imported but not used, and `message` is declared but not used: both are compile errors. Remove the
   import and print `message` (or remove it).

### Advanced answer
An executable contains machine code and a file format for one operating system. Windows expects the PE format;
`receipt-linux` is an ELF binary that only a Linux kernel can load.
