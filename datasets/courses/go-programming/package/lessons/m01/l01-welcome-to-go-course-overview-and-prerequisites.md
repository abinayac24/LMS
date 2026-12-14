## Learning objectives

By the end of this lesson you will be able to:

- explain what Go is, who created it and what problems it was designed to solve,
- describe where Go is used in industry today,
- list the prerequisites for this course and how the modules are organised,
- explain how lessons, practice sections, quizzes and assignments fit together.

## What is Go?

Go (often called *Golang* because of its old web address, golang.org) is an open-source programming language
created at Google in 2007 by Robert Griesemer, Rob Pike and Ken Thompson and released publicly in 2009. Version
1.0 arrived in 2012 together with the **Go 1 compatibility promise**: a program written for Go 1.0 still
compiles with today's toolchain. That promise is one of the reasons companies trust Go for long-lived systems.

The designers were frustrated by three things in large code bases at Google:

1. **Slow builds.** Big C++ programs took a very long time to compile. Go compiles a large project in seconds
   because of its simple dependency model: every file lists exactly what it imports, and unused imports are errors.
2. **Complexity.** Languages had grown huge feature sets. Go deliberately keeps the language small: there are
   only 25 keywords, one loop statement (`for`), no inheritance and no exceptions.
3. **Concurrency.** Servers handle thousands of requests at the same time. Go has concurrency built into the
   language through **goroutines** (very cheap threads managed by the Go runtime) and **channels** (typed pipes
   between goroutines).

## Key characteristics

| Characteristic | What it means for you |
|---|---|
| Statically typed | Type errors are found by the compiler before the program runs. |
| Compiled to native code | `go build` produces a single executable with no runtime to install. |
| Garbage collected | You do not free memory yourself; the runtime reclaims unused memory. |
| Built-in concurrency | `go f()` starts a goroutine; channels let goroutines communicate safely. |
| Rich standard library | HTTP servers, JSON, cryptography, testing and more ship with Go. |
| Opinionated tooling | `gofmt` formats code one way; `go vet` finds suspicious code; `go test` runs tests. |
| Cross-compilation | Build a Linux binary on Windows by setting `GOOS=linux`. |

## Where Go is used

Go is the language of cloud infrastructure: Docker, Kubernetes, Terraform, Prometheus and etcd are written
in Go. Companies use it for web APIs, microservices, command-line tools, networking software, DevOps tooling and
data pipelines. Job descriptions for "backend engineer", "platform engineer" and "site reliability engineer"
frequently list Go.

Go is a less natural fit for graphical desktop applications, mobile apps or machine-learning research, where other
ecosystems are stronger. Knowing where a tool shines is part of being a professional.

## Prerequisites

You need:

- a computer running Windows 10/11, macOS 12 or later, or a recent Linux distribution,
- permission to install software (or a machine where Go is already installed),
- a text editor; we recommend Visual Studio Code with the official Go extension (Lesson 2),
- basic command-line skills: opening a terminal, changing directory with `cd`, listing files.

Previous programming experience is helpful but not required. If you know another language, pay special attention
to the "Common mistakes" parts, which point out where Go differs from Python, Java or JavaScript.

## How this course is organised

The course has 18 modules. Modules 1-5 cover the fundamentals (syntax, types, control flow, functions,
collections). Modules 6-10 cover structuring programs (structs, methods, interfaces, pointers, errors, packages).
Modules 11-14 cover concurrency, files, JSON and HTTP. Modules 15-16 cover testing and real-world projects,
module 17 is the capstone (a concurrent URL-shortener REST API) and module 18 is the final assessment.

Every module follows the same rhythm:

- **Concepts** lessons explain one topic at a time. Each contains complete example programs with their exact
  output. Type them in yourself: typing code builds memory far better than reading it.
- **Practice** gives exercises at three levels plus a debugging task. Try them before reading the solutions.
- **Assessment** has a quiz (with an answer key at the end) and an assignment marked against a 100-point rubric.

## How to study effectively

- Run every example, then change it: alter a value, remove a line, and predict what happens before you run it.
- Read compiler errors carefully. Go's messages name the file, line and column, and are usually precise.
- Keep a "mistakes log": every time something surprises you, write down why.
- Do not skip the practice sections. Programming is a skill, not a set of facts.

## Common mistakes

- **Searching for "go" instead of "golang".** The word "go" is too common; search for "golang slices" or use
  the official documentation at go.dev.
- **Expecting Go to behave like an object-oriented language with classes.** Go has types and methods but no
  classes or inheritance; you will learn composition and interfaces instead.
- **Copying code without running it.** Every example in this course was run; you only learn by running it yourself.
