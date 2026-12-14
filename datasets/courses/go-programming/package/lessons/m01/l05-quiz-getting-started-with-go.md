## Learning objectives

- check your understanding of Go's design goals, installation, modules and the go command.

Answer every question on paper or in a scratch file first; the answer key with explanations is at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which function is the entry point of an executable Go program?

- A. init() in any package
- B. main() in package main
- C. Main() in package app
- D. start() in package main

**Q2.** *(True or false)* An unused local variable is only a warning in Go.

- True
- False

**Q3.** *(Multiple choice (several answers))* Which statements about Go modules are true?

- A. A module is defined by a go.mod file at its root
- B. A module must be inside $GOPATH/src
- C. go.sum stores checksums of dependencies
- D. go mod init creates go.mod

**Q4.** *(Predict the output)* What does this program print?

```go
package main

import "fmt"

func main() {
	fmt.Printf("x=%3d|\n", 7)
}
```

**Q5.** *(Fill in the blank)* The command that rewrites Go files in the standard layout is `go ____`.

**Q6.** *(Find the bug)* Why does this fail to compile?

```go
package main

import "fmt"

func main()
{
	fmt.Println("hi")
}
```

**Q7.** *(Multiple choice (one answer))* Which environment variable selects the target operating system for go build?

- A. GOROOT
- B. GOPATH
- C. GOOS
- D. GOBIN

**Q8.** *(Short answer)* Name two reasons the Go designers kept the language small.

**Q9.** *(True or false)* `fmt.Println("a", 1)` prints `a 1` followed by a newline.

- True
- False

**Q10.** *(Multiple choice (one answer))* Which tool reports a Printf verb that does not match its argument?

- A. go run
- B. go build
- C. go fmt
- D. go vet

---

## Answer key

Try every question before reading this part.

**Q1.** B (main() in package main)  
Execution starts in `func main()` of package `main`. `init` functions run before main but are not the entry point.

**Q2.** False  
It is a compile error (`declared and not used`). Go has no warnings.

**Q3.** A (A module is defined by a go.mod file at its root), C (go.sum stores checksums of dependencies), D (go mod init creates go.mod)  
A module may live anywhere, is defined by go.mod and go.sum records checksums. GOPATH/src is the legacy layout.

**Q4.** x=  7|  
`%3d` right-aligns 7 in three columns (two spaces then 7) and the format adds `|` with no newline issues.

**Q5.** fmt  
`go fmt` (which runs gofmt) formats code; the community expects every file to be gofmt-formatted.

**Q6.** The opening brace must be on the same line as `func main()`.  
Automatic semicolon insertion ends the line after `)`, leaving a stray `{`.

**Q7.** C (GOOS)  
`GOOS` (with `GOARCH` for the CPU) controls cross-compilation.

**Q8.** Faster compilation and readability/maintainability of large code bases.  
A small language is easier to learn, read and tool; together with explicit imports it keeps builds fast.

**Q9.** True  
Println separates operands by spaces and appends a newline.

**Q10.** D (go vet)  
`go vet` performs such static checks.
