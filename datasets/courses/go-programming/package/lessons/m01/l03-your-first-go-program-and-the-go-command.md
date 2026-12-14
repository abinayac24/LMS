## Learning objectives

By the end of this lesson you will be able to:

- write, run and build a Go program,
- explain every line of a minimal program: `package`, `import`, `func main`,
- print text with `fmt.Println`, `fmt.Print` and `fmt.Printf`,
- use `go run`, `go build`, `go fmt` and `go vet`,
- run the downloadable examples of this course.

## Anatomy of a Go program

Every Go source file starts with a **package clause**. An executable program must have a package named `main`
containing a function named `main`; that function is where execution begins. Code from other packages is brought
in with `import`. The examples below are complete programs: save one as `main.go` in your module folder.

## Running and building

| Command | What it does |
|---|---|
| `go run main.go` | Compiles to a temporary location and runs immediately. Best while learning. |
| `go run .` | Same, for all files of the package in the current directory. |
| `go build` | Produces an executable (`hello` or `hello.exe`) in the current directory. |
| `go fmt ./...` | Rewrites files in the standard format (tabs, spacing, alignment). |
| `go vet ./...` | Reports suspicious code, for example a `Printf` verb that does not match its argument. |

Go has no warnings: problems are either errors or fine. Two rules surprise beginners: an **unused import** and
an **unused local variable** are both compile errors. This keeps code clean.

## Printing with the fmt package

`fmt.Println` prints its arguments separated by spaces and ends with a newline. `fmt.Print` adds spaces only
between operands when neither is a string, and adds no newline. `fmt.Printf` takes a **format string** with
**verbs** such as `%d` (integer), `%s` (string), `%f` (float), `%v` (any value in default format), `%T` (the type)
and `%q` (quoted string). Width and precision go between `%` and the verb: `%6.2f` means width 6, 2 decimals.

## Running the course examples

Each module's last lesson has a downloadable text file with every example of the module. To run one:

1. Create a folder and run `go mod init example` in it (once).
2. Copy one example into `main.go` (replace the previous content).
3. Run `go run main.go` and compare with the expected output shown in the lesson.

#### Example: Hello, Go

```go
package main

import "fmt"

func main() {
	fmt.Println("Hello, Go!")
	fmt.Println("Go was released in", 2009)
}
```

Expected output:

```text
Hello, Go!
Go was released in 2009
```

- `package main` declares that this file belongs to the executable package `main`.
- `import "fmt"` loads the standard formatting package. The import path is a string.
- `func main()` takes no arguments and returns nothing. The program exits when `main` returns.
- `fmt.Println("Hello, Go!")` calls the exported function `Println` of package `fmt`. Exported names start
  with a capital letter.
- The second call prints two operands, a string and an integer, separated by a space.

#### Example: Formatted output with Printf

```go
package main

import "fmt"

func main() {
	name := "Asha"
	age := 21
	gpa := 3.456

	fmt.Printf("Name: %s, age: %d\n", name, age)
	fmt.Printf("GPA (2 decimals): %.2f\n", gpa)
	fmt.Printf("Padded: [%6d] [%-6s] [%8.3f]\n", age, name, gpa)
	fmt.Printf("Types: %T %T %T\n", name, age, gpa)
	fmt.Printf("Quoted: %q, any value: %v\n", name, []int{1, 2, 3})
	fmt.Print("Print ", "adds no newline", "\n")
	fmt.Println("Println", "adds spaces", 3, "and a newline")
}
```

Expected output:

```text
Name: Asha, age: 21
GPA (2 decimals): 3.46
Padded: [    21] [Asha  ] [   3.456]
Types: string int float64
Quoted: "Asha", any value: [1 2 3]
Print adds no newline
Println adds spaces 3 and a newline
```

- `name := "Asha"` is a short variable declaration; the type (`string`) is inferred. Module 2 covers this in depth.
- `%s` formats a string, `%d` an integer, and `\n` is a newline (Printf never adds one itself).
- `%.2f` rounds 3.456 to two decimals: `3.46`.
- `%6d` right-aligns 21 in 6 columns; `%-6s` left-aligns "Asha" in 6 columns; `%8.3f` uses 8 columns with 3 decimals.
- `%T` prints the type: untyped literals default to `string`, `int` and `float64`.
- `%q` adds double quotes; `%v` prints a slice as `[1 2 3]`.
- `fmt.Print` with only string operands adds no spaces, so the strings are joined exactly as written.

## What happens when you get it wrong

Delete the `"fmt"` import from the first example and run it. The compiler answers with something like
`undefined: fmt`. Now add `import "os"` without using it: `"os" imported and not used`. Declare `x := 5` without
using it: `declared and not used: x`. Each message gives `main.go:LINE:COLUMN`. Learning to read these quickly is
a core skill.

## Common mistakes

- **Opening brace on the next line.** `func main()` followed by `{` on a new line fails, because Go inserts a
  semicolon automatically at the end of the first line. Always keep `{` on the same line.
- **Single quotes for strings.** `'hello'` is a rune (character) literal and fails for more than one character.
  Use double quotes.
- **Forgetting `\n` with Printf**, so the next output continues on the same line.
- **Wrong verb**: `%d` with a string prints `%!d(string=Asha)`. `go vet` catches this.
- **Package name other than `main`** for a program: `go run` refuses with "package ... is not a main package".
