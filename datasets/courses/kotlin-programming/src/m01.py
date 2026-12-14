"""Module 1: Getting Started with Kotlin."""

L_OVERVIEW = {
    "title": "Welcome to Kotlin: course overview and prerequisites",
    "minutes": 30,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- describe what Kotlin is, who created it and where it is used,
- explain how Kotlin source code becomes a running program on the JVM,
- list the prerequisites and tools needed for this course,
- describe how the course is organised and how to study it effectively.

## What is Kotlin

Kotlin is a general-purpose, statically typed programming language designed by **JetBrains**, the company behind
IntelliJ IDEA. Version 1.0 was released in 2016. In 2017 Google announced official support for Kotlin on Android,
and in 2019 Android development became "Kotlin-first": new Android libraries and documentation are written for
Kotlin before anything else.

Kotlin was designed with four goals that you will notice throughout this course:

| Goal | What it means in practice |
|---|---|
| **Concise** | Less boilerplate than Java: a data class with equality, hashing and printing is one line. |
| **Safe** | The type system separates values that can be `null` from values that cannot, so most null-pointer errors are caught by the compiler. |
| **Interoperable** | Kotlin code can call any Java library and Java code can call Kotlin. Decades of Java libraries are available to you. |
| **Tool-friendly** | The language was designed together with the IDE, so code completion, refactoring and error highlighting are excellent. |

## Where Kotlin is used

- **Android apps**: the majority of professional Android apps are written in Kotlin; Jetpack Compose, the modern
  Android UI toolkit, is Kotlin-only.
- **Server-side applications**: frameworks such as Spring Boot and Ktor support Kotlin directly.
- **Multiplatform code**: Kotlin Multiplatform shares business logic between Android, iOS, desktop and the web.
- **Command-line tools and scripts**: a `.kts` file can be run as a script.
- **Build scripts**: Gradle build files are commonly written in the Kotlin DSL (`build.gradle.kts`).

## From source code to a running program

Kotlin is a **compiled** language. When you target the JVM (which this course does), the steps are:

1. You write source code in files ending in `.kt`.
2. The Kotlin compiler (`kotlinc`, or the compiler built into IntelliJ IDEA and Gradle) checks the code for errors
   and translates it into **JVM bytecode** (`.class` files, usually packaged in a `.jar`).
3. The **Java Virtual Machine** (part of the JDK) loads the bytecode and runs it.

```text
hello.kt  --kotlinc-->  hello.jar (bytecode)  --java -jar-->  running program
```

Because the compiler checks types before the program runs, many mistakes (calling a function that does not
exist, passing text where a number is expected, using a possibly-null value unsafely) are reported as
**compile-time errors**, long before a user can see them. Errors that can only be detected while the program runs,
such as dividing by zero or reading a missing file, are **runtime errors** (exceptions); module 12 covers them.

Kotlin can also be compiled to JavaScript, WebAssembly and native machine code (Kotlin/Native), but those targets
are outside the scope of this course.

## A first look at Kotlin code

```kotlin
fun main() {
    val language = "Kotlin"
    println("Hello from $language!")
}
```

Even this small program shows several Kotlin features:

- `fun` declares a function; `main` is where the program starts.
- `val` declares a read-only variable; its type (`String`) is **inferred** from the value.
- `$language` inside a string inserts the variable's value (a **string template**).
- No semicolons are needed at the end of lines.

## Prerequisites

You do not need previous programming experience, but you should be comfortable with:

- installing software and finding files and folders on your computer,
- opening a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS, a shell on Linux) and typing
  commands such as `cd` and `dir`/`ls`,
- basic arithmetic and reading English technical documentation.

If you already know Java, many concepts will be familiar; pay special attention to null safety, `val` versus
`var`, expressions such as `if` and `when`, and the collection functions, which work differently from Java.

## Course map

| Stage | Modules | Topics |
|---|---|---|
| Beginner | 1-5 | setup, variables and types, null safety, conditions and loops, functions |
| Intermediate | 6-11 | lambdas, collections, classes, inheritance and interfaces, data/sealed/enum classes, extensions and generics |
| Advanced | 12-15 | exceptions and files, coroutines, Flow, testing |
| Practical | 16-17 | Android and Jetpack Compose basics, real-world projects |
| Industry readiness | 18 | capstone project and final assessment |

## How to study this course

- **Type the examples yourself** rather than copying them. Typing forces you to notice every symbol.
- **Predict the output before running** a program, then compare. Each example shows its exact expected output.
- **Change one thing at a time** and run again: rename a variable, change a number, remove a line and read the
  compiler error. Error messages are a skill you learn by meeting them.
- **Do the practice lesson before the quiz.** The quizzes check understanding; the assignments check that you can
  write a working program on your own.
- **Keep a notes file** of mistakes you made and how you fixed them; it becomes your personal checklist.

## Common mistakes

- **Treating Kotlin as "just shorter Java".** Kotlin has its own idioms (expressions, null safety, immutable
  collections by default). Writing Java-style code in Kotlin syntax misses most of the benefits.
- **Skipping the toolchain setup.** Online playgrounds are handy for quick experiments, but you need a local JDK and
  IDE for the projects, file handling, coroutines and testing modules.
- **Ignoring compiler warnings.** A warning such as "variable is never used" or "condition is always true" often
  points at a real logic error.

## Key points

- Kotlin is a statically typed, compiled language from JetBrains, official for Android since 2017.
- On the JVM, `kotlinc` produces bytecode that the Java Virtual Machine runs.
- The compiler catches many mistakes, including most null-pointer problems, before the program runs.
- The course moves from language basics to coroutines, Flow, testing, Android and a capstone project.
''',
    "links": [
        ("https://kotlinlang.org/docs/home.html", "Kotlin documentation home (kotlinlang.org)"),
        ("https://www.youtube.com/watch?v=EExSSotojVI", "Video: Learn Kotlin Programming - Full Course for Beginners (freeCodeCamp.org)"),
    ],
}

L_INSTALL = {
    "title": "Installing the Kotlin toolchain on Windows, macOS and Linux",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- install a Java Development Kit (JDK) and check that it works,
- install IntelliJ IDEA and create a Kotlin project,
- install the Kotlin command-line compiler `kotlinc` on Windows, macOS or Linux,
- name the role of Android Studio and when you will need it.

## What you need and why

| Tool | Purpose | Needed for |
|---|---|---|
| **JDK 17 or 21** | Runs compiled Kotlin programs (`java`) and provides the Java standard library | every module |
| **IntelliJ IDEA** (Community Edition) | Editor, compiler, runner, debugger and Gradle integration in one | every module (recommended) |
| **`kotlinc`** | Kotlin compiler for the terminal | optional; useful for single files and scripts |
| **Android Studio** | IntelliJ-based IDE with the Android SDK and emulator | module 16 only |

Install software **only from the official sources** named below. Third-party download sites often bundle adware or
outdated versions.

## Step 1: install a JDK

Any OpenJDK distribution works. A common choice is **Eclipse Temurin** from Adoptium (adoptium.net), which provides
installers for every platform. Choose an LTS version: **21** (recommended) or 17.

- **Windows**: download the `.msi` installer for x64 (or aarch64 on ARM laptops). In the installer, enable
  *Set JAVA_HOME variable* and *Add to PATH*.
- **macOS**: download the `.pkg` installer matching your processor (aarch64 for Apple silicon, x64 for Intel).
- **Linux**: use the `.tar.gz` archive from Adoptium or your distribution's package, for example
  `sudo apt install openjdk-21-jdk` on Ubuntu/Debian or `sudo dnf install java-21-openjdk-devel` on Fedora.

IntelliJ IDEA can also download a JDK for you (*Project Structure > SDKs > Add SDK > Download JDK*), which is the
simplest option if you only work inside the IDE.

Check the installation in a **new** terminal window (old windows do not see a changed PATH):

```text
java -version
```

You should see a version line such as `openjdk version "21.0.5"`. If the command is not found, the JDK's `bin`
folder is not on your PATH.

## Step 2: install IntelliJ IDEA

Download IntelliJ IDEA from jetbrains.com/idea. The free **Community Edition** contains everything this course
needs; Kotlin support is built in.

- **Windows**: run the `.exe` installer. Optional choices such as *Add "bin" folder to the PATH* and the
  `.kt` file association are convenient.
- **macOS**: open the `.dmg` and drag IntelliJ IDEA into *Applications*.
- **Linux**: extract the `.tar.gz` and run `bin/idea.sh`, or install it via the JetBrains Toolbox App.

The **JetBrains Toolbox App** is an optional manager that installs and updates IntelliJ IDEA and Android Studio.

### Creating your first project

1. Choose **New Project**.
2. Select **Kotlin** as the language, **IntelliJ** (or Gradle with Kotlin DSL) as the build system and your JDK.
3. Name the project `kotlin-course` and click **Create**.
4. Right-click `src/main/kotlin` (or `src`), choose **New > Kotlin Class/File > File** and name it `Main`.
5. Type a `main` function; a green run arrow appears in the gutter next to it. Click it and choose **Run 'MainKt'**.

The output appears in the **Run** tool window at the bottom of the screen.

## Step 3 (optional): install the command-line compiler

The compiler is published on the official Kotlin GitHub releases page (github.com/JetBrains/kotlin/releases) as
`kotlin-compiler-<version>.zip`.

**Windows**

1. Download `kotlin-compiler-2.0.21.zip` (or a newer version) and extract it, for example to `C:\kotlinc`.
2. Add `C:\kotlinc\bin` to the *Path* user environment variable (*Settings > System > About > Advanced system
   settings > Environment Variables*).
3. Open a new terminal and run `kotlinc -version`.

**macOS**

- With Homebrew: `brew install kotlin`, or extract the ZIP and add its `bin` folder to your PATH in `~/.zshrc`.

**Linux**

- With SDKMAN!: `sdk install kotlin`
- With Snap: `sudo snap install --classic kotlin`
- Or extract the ZIP and add the `bin` folder to your PATH in `~/.bashrc`.

Check with:

```text
kotlinc -version
```

The compiler prints its version, for example `info: kotlinc-jvm 2.0.21 (JRE 21.0.5+11-LTS)`.

## Step 4 (module 16 only): Android Studio

Android Studio (developer.android.com/studio) is the official IDE for Android. It bundles its own JDK, the Android
SDK and the device emulator. It is a large download (several gigabytes after SDK installation), so install it when
you reach module 16. Everything in modules 1-15 runs in IntelliJ IDEA.

## Compiling and running from the terminal

Save this file as `hello.kt`:

```kotlin
fun main() {
    println("Hello from the command line")
}
```

Then compile and run it:

```text
kotlinc hello.kt -include-runtime -d hello.jar
java -jar hello.jar
```

| Part | Meaning |
|---|---|
| `kotlinc hello.kt` | compile the source file |
| `-include-runtime` | put the Kotlin standard library inside the jar so `java` can run it alone |
| `-d hello.jar` | write the result to `hello.jar` |
| `java -jar hello.jar` | start the JVM and run the `main` function found in the jar |

Compiling takes a few seconds because the compiler itself starts a JVM. For quick experiments you can also write a
**script** (`hello.main.kts` or any `.kts` file) and run it with `kotlinc -script hello.kts`; scripts contain
top-level statements and need no `main` function.

## Which approach should you use?

- **IntelliJ IDEA** for everything in the course: it compiles incrementally, shows errors while you type and has a
  debugger.
- **`kotlinc`** when you want to understand what the IDE does for you or to run a single downloaded example quickly.
- **Gradle** (module 15) once a project has dependencies such as kotlinx.coroutines or a test framework.

## Common mistakes

- **Testing in an old terminal window** after changing PATH. Close it and open a new one.
- **Installing only a JRE or relying on an old Java 8.** Install a full JDK, version 17 or newer.
- **Forgetting `-include-runtime`**: `java -jar` then fails with `NoClassDefFoundError: kotlin/jvm/internal/Intrinsics`
  because the Kotlin standard library is missing.
- **Naming the file `hello.kt` but running a class name**: the JVM class generated from `hello.kt` is `HelloKt`;
  with `-jar` you do not need to know it, but IDE run configurations show this name.
- **Downloading from unofficial mirrors.** Use adoptium.net (or your OS package manager), jetbrains.com,
  developer.android.com and the JetBrains GitHub releases page.

## Key points

- Install a JDK (21 LTS recommended), then IntelliJ IDEA Community Edition.
- `kotlinc file.kt -include-runtime -d file.jar` plus `java -jar file.jar` compiles and runs one file.
- Android Studio is only needed for the Android module.
''',
    "links": [
        ("https://kotlinlang.org/docs/command-line.html", "Kotlin command-line compiler (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/jvm-get-started.html", "Get started with Kotlin/JVM in IntelliJ IDEA (kotlinlang.org)"),
        ("https://www.jetbrains.com/idea/download/", "Download IntelliJ IDEA (JetBrains)"),
        ("https://adoptium.net/", "Eclipse Temurin JDK downloads (Adoptium)"),
        ("https://developer.android.com/studio", "Download Android Studio (Android Developers)"),
    ],
}

L_FIRST = {
    "title": "Your first Kotlin program and running the examples",
    "minutes": 40,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain every part of a minimal Kotlin program,
- print text with `println` and `print` and use string templates,
- read a line of input with `readln` and pass command-line arguments to `main`,
- run the downloadable examples of this course and compare their output.

## Anatomy of a Kotlin program

```kotlin
fun main() {
    println("Hello, Kotlin!")
}
```

| Part | Meaning |
|---|---|
| `fun` | keyword that declares a function |
| `main` | the name the JVM looks for: execution starts here |
| `()` | the parameter list; this `main` takes no parameters |
| `{ ... }` | the function body |
| `println("...")` | a standard-library function that prints its argument and then a line break |
| `"Hello, Kotlin!"` | a string literal |

Kotlin does not require a class around `main` (unlike Java) and does not need semicolons. Statements usually go on
separate lines. Indentation is not significant to the compiler, but the convention is four spaces.

## Printing

- `println(x)` prints `x` followed by a newline.
- `print(x)` prints `x` without a newline.
- `println()` with no argument prints an empty line.

Any value can be printed: numbers, booleans, strings, and later lists and objects.

## String templates

Inside a string, `$name` inserts the value of the variable `name`, and `${expression}` inserts the value of any
expression:

```kotlin
val apples = 3
println("I have $apples apples and ${apples * 2} halves")
```

Use the braces form whenever the expression is more than a plain variable name, for example `${name.length}` or
`${a + b}`. To print a literal dollar sign before a name, escape it: `"\$price"`.

## Comments

```kotlin
// a single-line comment

/* a block comment
   spanning several lines */

/** a KDoc comment documents the declaration that follows */
```

Comments are ignored by the compiler. Write them to explain *why* code does something, not to repeat *what* it does.

## Reading input

`readln()` reads one line from standard input and returns it as a `String`. To use it as a number, convert it with
`toInt()` or `toDouble()`. (`readlnOrNull()` returns `null` instead of failing at the end of input; module 3 explains
`null`.)

## Command-line arguments

`main` can declare a parameter `args: Array<String>` that receives the words typed after the program name:

```text
java -jar app.jar Kotlin JVM
```

Here `args[0]` is `"Kotlin"` and `args[1]` is `"JVM"`. In IntelliJ IDEA, set them under
*Run > Edit Configurations > Program arguments*.

## How to run the course examples

Every example in this course is a complete file. To run one:

1. Copy it into a file called `main.kt` (or into `Main.kt` in your IntelliJ project, replacing its contents).
2. In IntelliJ IDEA click the green run arrow next to `fun main`. On the command line run
   `kotlinc main.kt -include-runtime -d main.jar` and then `java -jar main.jar`.
3. If the example lists **Input used for this run**, type those lines when the program waits, or pipe a file:
   `java -jar main.jar < input.txt`.
4. Compare your output with **Expected output**. It should match exactly.

The last lesson of each module has a downloadable text file with every example of that module, each preceded by a
line naming it. Examples in the coroutine and Flow modules need the `kotlinx-coroutines-core` library; module 13
shows how to add it with Gradle.
''',
    "code": [
        {
            "name": "Hello, Kotlin",
            "source": r'''
fun main() {
    println("Hello, Kotlin!")
}
''',
            "output": "Hello, Kotlin!",
            "explain": r'''
- `fun main()` declares the entry point.
- `println` writes the text and a line break to standard output.
''',
        },
        {
            "name": "String templates and print versus println",
            "source": r'''
fun main() {
    val name = "Asha"
    val year = 2024
    val nextYear = year + 1

    println("Hello, $name!")
    println("Next year is $nextYear.")
    println("Your name has ${name.length} letters.")
    print("print does not add a new line, ")
    println("println does.")
    println()
    println("The line above is empty.")
}
''',
            "output": "Hello, Asha!\nNext year is 2025.\nYour name has 4 letters.\nprint does not add a new line, println does.\n\nThe line above is empty.",
            "explain": r'''
- `val name = "Asha"` creates a read-only `String` variable; `year` and `nextYear` are `Int`s (module 2).
- `$name` and `$nextYear` insert variable values into the text.
- `${name.length}` needs braces because it is an expression (a property access), not a bare name.
- `print` leaves the cursor on the same line, so the next `println` continues that line.
- `println()` with no argument prints an empty line.
''',
        },
        {
            "name": "Reading input with readln",
            "source": r'''
fun main() {
    print("What is your name? ")
    val name = readln()
    print("How old are you? ")
    val age = readln().toInt()
    println("Hi $name, in ten years you will be ${age + 10}.")
}
''',
            "stdin": "Ravi\n21\n",
            "output": "What is your name? How old are you? Hi Ravi, in ten years you will be 31.",
            "explain": r'''
- The prompts use `print`, so the cursor stays after the question when you type interactively.
- `readln()` returns the next input line (`"Ravi"`, then `"21"`) without the line break.
- `toInt()` converts the text `"21"` to the number 21 so arithmetic works.
- When the input comes from a file or pipe, the typed text is not shown, which is why the expected output has all
  prompts on one line. In the IDE you would see your typed answers between them.
''',
        },
        {
            "name": "Command-line arguments",
            "source": r'''
fun main(args: Array<String>) {
    println("Received ${args.size} argument(s)")
    for (arg in args) {
        println("- $arg")
    }
}
''',
            "args": ["Kotlin", "JVM"],
            "output": "Received 2 argument(s)\n- Kotlin\n- JVM",
            "explain": r'''
- `args: Array<String>` receives the words after the program name (`java -jar main.jar Kotlin JVM`).
- `args.size` is the number of arguments.
- `for (arg in args)` visits each element in order; loops are covered in module 4.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Misspelling `main`** (for example `Main`): the program compiles, but there is no entry point and nothing runs
  (the IDE shows no run arrow).
- **Using single quotes for text**: `'Hello'` is an error; single quotes are for a single `Char` such as `'H'`.
- **Forgetting braces in a template**: `"$name.length"` prints the name followed by `.length`; write
  `"${name.length}"`.
- **Calling `readln().toInt()` on text that is not a number**: it throws `NumberFormatException`. Module 3 shows
  the safe `toIntOrNull()`.

## Key points

- A program starts in `fun main()`; `println`/`print` write output.
- String templates `$name` and `${expression}` build text from values.
- `readln()` reads a line; `main(args: Array<String>)` receives command-line arguments.
''',
    "links": [
        ("https://kotlinlang.org/docs/strings.html", "Strings and string templates (kotlinlang.org)"),
    ],
}

L_PRACTICE = {
    "title": "Practice: first programs",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- write, compile and run small Kotlin programs on your own,
- combine `val`, arithmetic and string templates to produce formatted output,
- read compiler error messages and fix simple mistakes.

Work through the exercises in order. Try each one in your IDE before reading the solution.

## Exercise 1 (beginner): introduce yourself

Write a program that stores your first name, your favourite programming language and the number of hours per week
you plan to study, and prints three lines such as:

```text
My name is Lena.
I am learning Kotlin.
I will study 6 hours per week, which is 312 hours per year.
```

Hint: there are 52 weeks in a year; compute the yearly total inside a template with `${...}`.

## Exercise 2 (beginner): rectangle calculator

Store the width and height of a rectangle (whole numbers) and print its area and perimeter.

## Exercise 3 (intermediate): temperature table

Read a temperature in degrees Celsius from the input (a whole number) and print it converted to Fahrenheit and to
Kelvin. Use the formulas `F = C * 9 / 5 + 32` and `K = C + 273.15`. Print Fahrenheit with one decimal place
(`"%.1f".format(value)` formats a `Double` with one decimal) and Kelvin with two.

## Exercise 4 (debugging): fix the program

The following program does not compile. Find the three mistakes before reading the explanation.

```kotlin
fun main() {
    val city = 'Pune'
    val population = 3100000
    println("City: $city")
    population = population + 1
    println("Population next year: ${population}")
    printn("Done")
}
```

What is wrong:

1. `'Pune'` uses single quotes. Single quotes hold exactly one `Char`; text needs double quotes: `"Pune"`.
2. `population` is declared with `val`, which cannot be reassigned. Either declare it with `var` or create a new
   `val nextYear = population + 1`.
3. `printn` is a typo for `println`. The compiler reports an *unresolved reference*.

Read each error message the compiler gives you: it names the file, line and column (for example
`main.kt:5:5`), which points you straight at the problem.

## Exercise 5 (advanced, real-world scenario): receipt printer

A small shop wants a receipt line for a purchase. Given an item name, a unit price in paise (whole number, to avoid
rounding problems) and a quantity, print the item, quantity, unit price and total in rupees with two decimals, using
fixed-width columns. Money is stored in the smallest unit (paise, cents) in real systems for exactly this reason:
whole numbers never have rounding errors.

## Solutions
''',
    "code": [
        {
            "name": "Solution 1: introduce yourself",
            "source": r'''
fun main() {
    val name = "Lena"
    val language = "Kotlin"
    val hoursPerWeek = 6

    println("My name is $name.")
    println("I am learning $language.")
    println("I will study $hoursPerWeek hours per week, which is ${hoursPerWeek * 52} hours per year.")
}
''',
            "output": "My name is Lena.\nI am learning Kotlin.\nI will study 6 hours per week, which is 312 hours per year.",
            "explain": "`${hoursPerWeek * 52}` evaluates the multiplication (6 * 52 = 312) inside the template.",
        },
        {
            "name": "Solution 2: rectangle calculator",
            "source": r'''
fun main() {
    val width = 7
    val height = 4
    val area = width * height
    val perimeter = 2 * (width + height)

    println("Rectangle $width x $height")
    println("Area: $area")
    println("Perimeter: $perimeter")
}
''',
            "output": "Rectangle 7 x 4\nArea: 28\nPerimeter: 22",
            "explain": "Parentheses make the addition happen before the multiplication: 2 * (7 + 4) = 22.",
        },
        {
            "name": "Solution 3: temperature table",
            "source": r'''
fun main() {
    print("Temperature in Celsius: ")
    val celsius = readln().toInt()
    val fahrenheit = celsius * 9 / 5.0 + 32
    val kelvin = celsius + 273.15

    println()
    println("Celsius:    $celsius")
    println("Fahrenheit: ${"%.1f".format(fahrenheit)}")
    println("Kelvin:     ${"%.2f".format(kelvin)}")
}
''',
            "stdin": "37\n",
            "output": "Temperature in Celsius: \nCelsius:    37\nFahrenheit: 98.6\nKelvin:     310.15",
            "explain": r'''
- `celsius * 9` is `333` (an `Int`); dividing by `5.0` (a `Double`) gives `66.6`, so the result is a `Double`.
  Writing `/ 5` would use whole-number division and lose the fraction (`333 / 5` is `66`).
- `"%.1f".format(fahrenheit)` rounds `98.6` to one decimal; `"%.2f"` prints `310.15`.
- The empty `println()` ends the prompt line, because piped input is not echoed.
''',
        },
        {
            "name": "Solution 5: receipt printer",
            "source": r'''
fun main() {
    val item = "Notebook"
    val unitPricePaise = 4550
    val quantity = 3
    val totalPaise = unitPricePaise * quantity

    val unitRupees = unitPricePaise / 100.0
    val totalRupees = totalPaise / 100.0

    println("Item".padEnd(12) + "Qty".padStart(5) + "Price".padStart(10) + "Total".padStart(10))
    println(item.padEnd(12) + quantity.toString().padStart(5) +
        "%.2f".format(unitRupees).padStart(10) + "%.2f".format(totalRupees).padStart(10))
}
''',
            "output": "Item          Qty     Price     Total\nNotebook        3     45.50    136.50",
            "explain": r'''
- Prices are kept in paise (`4550`), so `4550 * 3 = 13650` is exact.
- Division by `100.0` converts to rupees only for display.
- `padEnd(12)` adds spaces after the text up to 12 characters; `padStart(10)` adds spaces before it, which
  right-aligns numbers in a column.
- A statement can continue on the next line after an operator such as `+`.
''',
        },
    ],
}

QUIZ = {
    "title": "Quiz: getting started with Kotlin",
    "minutes": 20,
    "body": r'''
## Learning objectives

This quiz checks that you can:

- explain how a Kotlin program is compiled and run,
- recognise the parts of a minimal program,
- predict the output of programs that use `print`, `println` and string templates.
''',
    "quiz": [
        {"type": "mcq", "q": "Which company created Kotlin?",
         "options": ["Google", "JetBrains", "Oracle", "Microsoft"], "answer": 1,
         "explain": "Kotlin was designed by JetBrains; Google later adopted it as an official Android language."},
        {"type": "mcq", "q": "What does `kotlinc` produce when you target the JVM?",
         "options": ["Machine code for your processor", "JVM bytecode (class files, often in a jar)", "JavaScript", "Python bytecode"],
         "answer": 1,
         "explain": "The Kotlin/JVM compiler emits bytecode that the Java Virtual Machine runs."},
        {"type": "truefalse", "q": "A Kotlin program must wrap `main` inside a class, as in Java.", "answer": False,
         "explain": "`main` can be a top-level function in a `.kt` file."},
        {"type": "output", "q": "What does this program print?",
         "code": 'fun main() {\n    val n = 4\n    print("n=$n ")\n    println("double=${n * 2}")\n    println("done")\n}',
         "answer": "n=4 double=8\ndone",
         "explain": "`print` does not end the line, so `double=8` follows on the same line; `done` is on the next line."},
        {"type": "fill", "q": "Complete the command that compiles `app.kt` into a self-contained jar: `kotlinc app.kt ______ -d app.jar`",
         "answer": "-include-runtime",
         "explain": "Without `-include-runtime` the jar lacks the Kotlin standard library and `java -jar` fails."},
        {"type": "multi", "q": "Which of these are valid ways to insert values into a Kotlin string? (choose all)",
         "options": ['"$name"', '"${name.length}"', '"{name}"', '"${a + b}"'], "answer": [0, 1, 3],
         "explain": "`$name` and `${expression}` are templates. `{name}` without a dollar sign is printed literally."},
        {"type": "debug", "q": "Why does this line not compile?",
         "code": "val greeting = 'Hello'", "answer": "Single quotes are for one Char; text must use double quotes: \"Hello\".",
         "explain": "A character literal contains exactly one character, so `'Hello'` is a syntax error."},
        {"type": "short", "q": "Which tool do you need only for the Android module, and why is it not needed earlier?",
         "answer": "Android Studio; modules 1-15 are plain JVM programs that IntelliJ IDEA or kotlinc can compile and run, while Android needs the Android SDK and emulator that Android Studio provides.",
         "explain": "Android Studio bundles the Android SDK, build tools and emulator, which ordinary Kotlin programs do not need."},
        {"type": "mcq", "q": "What does `readln()` return?",
         "options": ["An Int", "The next line of input as a String", "A Char", "Nothing; it only waits"], "answer": 1,
         "explain": "It returns the line as text; convert it with `toInt()` or `toDouble()` for numbers."},
        {"type": "truefalse", "q": "After changing the PATH variable you should open a new terminal window before testing `java -version`.",
         "answer": True, "explain": "Existing terminal windows keep the environment they started with."},
    ],
}

ASSIGNMENT = {
    "title": "Assignment: personal profile card",
    "minutes": 60,
    "body": r'''
## Learning objectives

This assignment checks that you can:

- create a project and run a program you wrote from scratch,
- use read-only variables, arithmetic and string templates,
- format aligned console output with `padEnd` and `repeat`.
''',
    "assignment": {
        "title": "Personal profile card",
        "brief": r'''
Write a program that prints a profile card framed by a border. The card shows a name, a city, an age computed from a
birth year and the current year, and the language being learned. The border must adapt to the longest line, so the
card stays rectangular when the values change. Finally, print how many letters the name has, not counting spaces.
''',
        "requirements": [
            "Store name, city, language, birth year and current year in `val`s; compute the age.",
            "Build the four card lines with string templates.",
            "Compute the width of the longest line (use `maxOf`, which returns the larger of two numbers).",
            "Print a border of `+`, `-` and `+` that is exactly four characters wider than the longest line.",
            "Print each line as `| text |`, padded with `padEnd` so the right-hand `|` characters line up.",
            "Print the number of letters in the name without spaces (`replace(\" \", \"\")` removes spaces).",
            "Changing any value (for example a longer city name) must still produce a correct rectangle.",
        ],
        "rubric": [
            ("Program compiles and runs without errors", 15),
            ("Values stored in well-named vals; age computed, not typed", 15),
            ("Border width computed from the longest line", 20),
            ("Lines padded so the right border aligns", 20),
            ("Letter count without spaces is correct", 10),
            ("Works when values change (tested with at least one other set of values)", 10),
            ("Readable code: formatting, naming, a short comment explaining the width calculation", 10),
        ],
        "hints": [
            "`\"-\".repeat(5)` produces `-----`.",
            "`\"Age: 24\".padEnd(16)` adds spaces up to 16 characters.",
            "`maxOf(maxOf(a, b), maxOf(c, d))` finds the largest of four numbers.",
        ],
        "solution": {
            "name": "Profile card",
            "source": r'''
fun main() {
    val name = "Meera Iyer"
    val city = "Chennai"
    val language = "Kotlin"
    val birthYear = 2001
    val currentYear = 2025
    val age = currentYear - birthYear

    val line1 = "Name: $name"
    val line2 = "City: $city"
    val line3 = "Age: $age"
    val line4 = "Learning: $language"

    // The card is as wide as its longest line, plus "| " and " |".
    val width = maxOf(maxOf(line1.length, line2.length), maxOf(line3.length, line4.length))
    val border = "+" + "-".repeat(width + 2) + "+"

    println(border)
    println("| " + line1.padEnd(width) + " |")
    println("| " + line2.padEnd(width) + " |")
    println("| " + line3.padEnd(width) + " |")
    println("| " + line4.padEnd(width) + " |")
    println(border)
    println("Letters in name: ${name.replace(" ", "").length}")
}
''',
            "output": "+------------------+\n| Name: Meera Iyer |\n| City: Chennai    |\n| Age: 24          |\n| Learning: Kotlin |\n+------------------+\nLetters in name: 9",
            "explain": r'''
- The longest lines are `Name: Meera Iyer` and `Learning: Kotlin` (16 characters), so `width` is 16 and the border
  has 18 dashes (`width + 2`, for the spaces next to the bars).
- `padEnd(width)` fills shorter lines with spaces so every right-hand `|` lands in the same column.
- `name.replace(" ", "")` is `MeeraIyer`, whose length is 9.
''',
        },
    },
}

MODULE = {
    "title": "Getting Started with Kotlin",
    "description": "What Kotlin is, installing the JDK, IntelliJ IDEA and kotlinc on Windows, macOS and Linux, and writing, compiling and running your first programs.",
    "sections": [
        {"title": "Concepts", "description": "Course overview, toolchain installation and the first program.",
         "lessons": [L_OVERVIEW, L_INSTALL, L_FIRST]},
        {"title": "Practice", "description": "Graded exercises with solutions.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and programming assignment.", "lessons": [QUIZ, ASSIGNMENT]},
    ],
}
