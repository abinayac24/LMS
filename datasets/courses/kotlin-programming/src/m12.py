"""Module 12: Exception Handling and File Handling."""

L_EXCEPTIONS = {
    "title": "Exceptions: try, catch, finally and throw",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what an exception is and what happens when nobody catches it,
- handle exceptions with `try`, `catch` and `finally`, in the right order,
- use `try` as an expression that produces a value,
- throw built-in exceptions and define your own exception classes,
- explain the `Nothing` type and why Kotlin has no checked exceptions.

## What is an exception

An **exception** is an object that signals that something went wrong while the program was running: text that is not
a number, a division by zero, a missing file, a network failure. When code **throws** an exception, normal execution
stops immediately and the runtime looks for a matching handler, walking back through the functions that called the
current one. If it reaches `main` without finding one, the program ends and prints a stack trace such as:

```text
Exception in thread "main" java.lang.NumberFormatException: For input string: "abc"
	at java.base/java.lang.NumberFormatException.forInputString(NumberFormatException.java:67)
	at java.base/java.lang.Integer.parseInt(Integer.java:662)
	at MainKt.main(main.kt:2)
```

Read a stack trace from the top: the first line is the exception class and its **message**; the `at` lines show where
it happened, most recent call first. Find the first line that mentions your own file (`main.kt:2`): that is usually
where to start looking.

All exceptions in Kotlin are subclasses of `Throwable`. The ones you meet most often:

| Exception | Typical cause |
|---|---|
| `NumberFormatException` | `"abc".toInt()` |
| `ArithmeticException` | integer division by zero (`/ by zero`) |
| `IndexOutOfBoundsException` | `list[10]` on a shorter list |
| `NullPointerException` | `!!` on a `null` value, or a null coming from Java code |
| `IllegalArgumentException` | a function received an invalid argument (`require` throws it) |
| `IllegalStateException` | an object is in the wrong state for the call (`check` and `error` throw it) |
| `NoSuchElementException` | `first()` on an empty list, `iterator.next()` past the end |
| `FileNotFoundException`, `IOException` | file and network problems |

## try, catch and finally

```kotlin
try {
    // code that might throw
} catch (e: NumberFormatException) {
    // runs only if a NumberFormatException (or a subclass) was thrown
} catch (e: IllegalArgumentException) {
    // a second handler for another type
} finally {
    // always runs: after success, after a handled exception, even after an unhandled one
}
```

- The `catch` blocks are checked **from top to bottom**, and the **first** one whose type matches runs. Because
  `NumberFormatException` is a subclass of `IllegalArgumentException`, it must come **first**; otherwise the more
  general handler catches everything and the specific one never runs.
- `finally` is for cleanup that must happen no matter what: closing a file, releasing a lock, printing "done".
- You can have `try` with only `finally`, or with one or more `catch` blocks, or both.
- The variable `e` gives you the exception object: `e.message` (may be `null`), `e.cause`, `e.stackTrace`.

## try is an expression

Like `if` and `when`, `try` produces a value: the last expression of the `try` block, or of the `catch` block that ran.
The `finally` block does not affect the value.

```kotlin
val port = try { text.toInt() } catch (e: NumberFormatException) { 8080 }
```

This is often neater than declaring a `var` and assigning it in two places. For the very common "parse or fall back"
case the standard library also offers `toIntOrNull()`, which returns `null` instead of throwing.

## Throwing exceptions

`throw` creates the exception you choose:

```kotlin
if (age < 0) throw IllegalArgumentException("Age cannot be negative: $age")
```

Write messages that say what was wrong **and** the offending value; they appear in logs and stack traces.
`throw` is itself an expression of type `Nothing`, so it can appear on the right of the Elvis operator:

```kotlin
val name = input ?: throw IllegalArgumentException("name is missing")
```

### The Nothing type

`Nothing` is the type of an expression that never completes normally. A function declared to return `Nothing` always
throws (or loops forever). The compiler uses this: after `val x = y ?: fail("...")`, it knows `x` is not null. The
standard library function `error("message")` is such a function: it throws `IllegalStateException`.

## Defining your own exceptions

A custom exception is a class that extends `Exception` (or a more specific type). Extra properties carry details that
the handler can use:

```kotlin
class InsufficientFundsException(val needed: Int, val available: Int) :
    Exception("Need $needed but only $available available")
```

Create custom exceptions when callers need to react to *your* specific failure differently from other failures.
Otherwise the built-in `IllegalArgumentException` and `IllegalStateException` are usually enough.

## No checked exceptions

Java distinguishes **checked** exceptions (which every caller must declare or catch) from unchecked ones. Kotlin has
**no checked exceptions**: you are never forced to catch anything. This avoids empty `catch` blocks written only to
satisfy the compiler, but it means *you* must decide where handling makes sense. When Kotlin code is called from Java
and you want Java callers to see a checked exception, annotate the function with `@Throws(IOException::class)`.

### Where should you catch?

Catch an exception where you can **do something useful** about it: show a message, use a default, retry, or convert
it into a result. Do not wrap every line in `try`/`catch`. A common structure is: low-level functions throw, a
high-level function (for example the one handling one request or one input line) catches, reports and continues.
''',
    "code": [
        {
            "name": "Ordered catch blocks and finally",
            "source": r'''
fun parseAge(text: String): Int {
    val age = text.toInt()
    if (age < 0) throw IllegalArgumentException("Age cannot be negative: $age")
    return age
}

fun main() {
    val inputs = listOf("42", "abc", "-5")
    for (input in inputs) {
        try {
            val age = parseAge(input)
            println("Parsed $age")
        } catch (e: NumberFormatException) {
            println("Not a number: ${e.message}")
        } catch (e: IllegalArgumentException) {
            println("Invalid: ${e.message}")
        } finally {
            println("Finished '$input'")
        }
    }
}
''',
            "output": "Parsed 42\nFinished '42'\nNot a number: For input string: \"abc\"\nFinished 'abc'\nInvalid: Age cannot be negative: -5\nFinished '-5'",
            "explain": r'''
- `parseAge` lets `toInt()` throw for text that is not a number and throws `IllegalArgumentException` itself for a
  negative age.
- For `"42"` no exception occurs: `Parsed 42` is printed, then `finally` runs.
- For `"abc"`, `toInt()` throws `NumberFormatException`; the first `catch` matches. Its message is
  `For input string: "abc"`. `finally` still runs.
- For `"-5"`, our own `throw` is caught by the second handler.
- If the two `catch` blocks were swapped, `"abc"` would be reported as `Invalid: ...`, because a
  `NumberFormatException` *is an* `IllegalArgumentException`.
''',
        },
        {
            "name": "try as an expression",
            "source": r'''
fun safeDivide(a: Int, b: Int): Int? = try {
    a / b
} catch (e: ArithmeticException) {
    println("Caught: ${e.message}")
    null
}

fun main() {
    println(safeDivide(10, 2))
    println(safeDivide(7, 0))
    val n = try { "12".toInt() } catch (e: NumberFormatException) { 0 }
    val m = try { "twelve".toInt() } catch (e: NumberFormatException) { 0 }
    println("n=$n m=$m")
}
''',
            "output": "5\nCaught: / by zero\nnull\nn=12 m=0",
            "explain": r'''
- `safeDivide` is a single-expression function whose body is a `try` expression: `a / b` if it works, otherwise the
  value of the `catch` block, `null`. The return type `Int?` allows that.
- Integer division by zero throws `ArithmeticException` with the message `/ by zero`. (Dividing a `Double` by zero
  does **not** throw; it gives `Infinity`.)
- `n` and `m` are assigned from `try` expressions: `12` succeeds, `"twelve"` falls back to `0`.
''',
        },
        {
            "name": "A custom exception and a Nothing-returning helper",
            "source": r'''
class InsufficientFundsException(val needed: Int, val available: Int) :
    Exception("Need $needed but only $available available")

class Account(private var balance: Int) {
    fun withdraw(amount: Int) {
        if (amount > balance) throw InsufficientFundsException(amount, balance)
        balance -= amount
        println("Withdrew $amount, balance $balance")
    }
}

fun fail(message: String): Nothing = throw IllegalStateException(message)

fun main() {
    val account = Account(100)
    try {
        account.withdraw(30)
        account.withdraw(90)
        println("This line is skipped")
    } catch (e: InsufficientFundsException) {
        println("Error: ${e.message}")
        println("Short by ${e.needed - e.available}")
    }

    val config: String? = null
    try {
        val value = config ?: fail("config missing")
        println(value.length)
    } catch (e: IllegalStateException) {
        println("Caught ${e.javaClass.simpleName}: ${e.message}")
    }
}
''',
            "output": "Withdrew 30, balance 70\nError: Need 90 but only 70 available\nShort by 20\nCaught IllegalStateException: config missing",
            "explain": r'''
- `InsufficientFundsException` extends `Exception`, passes a message to the parent constructor and keeps `needed` and
  `available` as properties for the handler.
- The first withdrawal succeeds (balance 70). The second throws, so `This line is skipped` never runs; control jumps
  to the matching `catch`, which can read `e.needed` and `e.available`.
- `fail` returns `Nothing`, so `config ?: fail(...)` has type `String`: the compiler knows `value` cannot be null and
  allows `value.length` without a safe call.
- `e.javaClass.simpleName` gives the class name without the package.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Catching the general type first.** `catch (e: Exception)` before a specific handler makes the specific one dead
  code.
- **Swallowing exceptions**: `catch (e: Exception) {}` hides real bugs. At least log the message, or let it propagate.
- **Catching `Throwable` or `Error`.** `OutOfMemoryError` and `StackOverflowError` mean the program cannot continue
  safely; do not try to handle them in ordinary code.
- **Using exceptions for normal control flow**, for example to leave a loop. Use `toIntOrNull`, `getOrNull` or a
  condition when the "failure" is an expected case.
- **Returning from `finally`.** A `return` in `finally` overrides the result of `try` and silently discards an
  exception. Keep `finally` for cleanup.
- **Losing the original cause** when wrapping: pass it on, `throw ReportException("load failed", e)`, so the stack
  trace shows both.

## Key points

- An uncaught exception ends the program with a stack trace; read its first line and the first frame in your code.
- `catch` blocks are tried top to bottom: put specific types first. `finally` always runs.
- `try` is an expression; `throw` has type `Nothing`.
- Kotlin has no checked exceptions: catch where you can do something useful.
''',
    "links": [
        ("https://kotlinlang.org/docs/exceptions.html", "Exceptions (kotlinlang.org)"),
    ],
}

L_RESULT = {
    "title": "Result, require and check",
    "minutes": 40,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- validate arguments and state with `require`, `check`, `requireNotNull` and `error`,
- wrap code that may throw in `runCatching` and work with the resulting `Result`,
- choose between throwing, returning `null` and returning a `Result`.

## Preconditions: fail fast with a clear message

Many bugs are cheaper to find when a function refuses bad input immediately instead of producing a wrong answer
later. The standard library provides small functions for this:

| Function | Throws | Use it for |
|---|---|---|
| `require(condition) { "message" }` | `IllegalArgumentException` | checking **arguments** passed by the caller |
| `requireNotNull(value) { "message" }` | `IllegalArgumentException` | an argument that must not be null; returns it as non-null |
| `check(condition) { "message" }` | `IllegalStateException` | checking the **state** of an object or program |
| `checkNotNull(value) { "message" }` | `IllegalStateException` | state that must not be null |
| `error("message")` | `IllegalStateException` | an unreachable or impossible situation |

The message is a lambda, so the text is only built when the check fails. After `require(x != null)` or
`val y = requireNotNull(x)`, the compiler knows the value is not null (smart cast).

Which one to choose? Ask *whose fault is it?* If the caller passed a bad value, use `require`. If the call is valid but
the object is not ready for it (for example "not connected yet", "already closed"), use `check`.

```kotlin
fun setVolume(level: Int) {
    require(level in 0..100) { "Volume must be 0..100, was $level" }
    check(isPoweredOn) { "Device is off" }
    volume = level
}
```

Validation inside a class's `init` block guarantees that no invalid object can ever be created, so every method can
rely on the invariant.

## Three ways to report failure

| Approach | Signature | Good when |
|---|---|---|
| throw | `fun parse(s: String): Int` | failure is a bug or truly exceptional; callers usually cannot continue |
| return `null` | `fun parse(s: String): Int?` | there is only one obvious kind of failure and no detail is needed |
| return `Result` | `fun parse(s: String): Result<Int>` | callers need to know *why* it failed but should not be forced into `try`/`catch` |

## Result and runCatching

`Result<T>` is a standard-library class that holds **either** a successful value of type `T` **or** the exception that
occurred. `runCatching { ... }` runs a block and captures the outcome:

```kotlin
val result: Result<Int> = runCatching { "42".toInt() }
```

Useful members:

| Member | Meaning |
|---|---|
| `isSuccess`, `isFailure` | which case it is |
| `getOrNull()` | the value, or `null` on failure |
| `exceptionOrNull()` | the exception, or `null` on success |
| `getOrDefault(v)` | the value, or `v` on failure |
| `getOrElse { e -> ... }` | the value, or compute a fallback from the exception |
| `getOrThrow()` | the value, or rethrow the exception |
| `map { }` | transform a success value, keep a failure unchanged |
| `fold(onSuccess = { }, onFailure = { })` | turn both cases into one value |
| `onSuccess { }`, `onFailure { }` | run side effects and return the same `Result` |

You can also build results yourself with `Result.success(value)` and `Result.failure(exception)`.

`toString()` of a result prints `Success(value)` or `Failure(exception)`, which is handy when debugging.

### A note on cancellation

`runCatching` catches **every** exception, including `CancellationException`, which coroutines (module 13) use to
stop work. Inside coroutines, prefer catching specific exception types so cancellation is not accidentally swallowed.

## Putting it together

A typical layered design:

1. Low-level functions validate with `require` and throw on bad input.
2. A service function wraps a risky operation with `runCatching` and returns `Result`.
3. The user-interface layer folds the `Result` into a message.

This keeps the error decision in one place and the rest of the code simple.
''',
    "code": [
        {
            "name": "require, check and requireNotNull",
            "source": r'''
class Thermostat(initial: Int) {
    var target: Int = initial
        private set
    private var running = false

    init {
        require(initial in 10..30) { "Initial target must be 10..30, was $initial" }
    }

    fun start() {
        running = true
    }

    fun setTarget(value: Int) {
        check(running) { "Thermostat is not running" }
        require(value in 10..30) { "Target must be 10..30, was $value" }
        target = value
    }
}

fun main() {
    try {
        Thermostat(5)
    } catch (e: IllegalArgumentException) {
        println("1: ${e.message}")
    }
    val t = Thermostat(20)
    try {
        t.setTarget(22)
    } catch (e: IllegalStateException) {
        println("2: ${e.message}")
    }
    t.start()
    try {
        t.setTarget(35)
    } catch (e: IllegalArgumentException) {
        println("3: ${e.message}")
    }
    t.setTarget(24)
    println("4: target is ${t.target}")

    val name: String? = null
    try {
        val n = requireNotNull(name) { "name is required" }
        println(n.uppercase())
    } catch (e: IllegalArgumentException) {
        println("5: ${e.message}")
    }
}
''',
            "output": "1: Initial target must be 10..30, was 5\n2: Thermostat is not running\n3: Target must be 10..30, was 35\n4: target is 24\n5: name is required",
            "explain": r'''
- The `init` block runs during construction, so `Thermostat(5)` never produces an object: `require` throws
  `IllegalArgumentException` with the lazily built message.
- `setTarget(22)` is a valid argument, but the thermostat is not running: `check` throws `IllegalStateException`.
- After `start()`, `setTarget(35)` passes `check` but fails `require`.
- `setTarget(24)` succeeds. `target` has a `private set`, so code outside the class can read it but not change it.
- `requireNotNull(name)` would return a non-null `String`; here `name` is null, so it throws.
''',
        },
        {
            "name": "Result and runCatching",
            "source": r'''
fun parsePort(text: String): Result<Int> = runCatching {
    val port = text.trim().toInt()
    require(port in 1..65535) { "Port out of range: $port" }
    port
}

fun main() {
    val inputs = listOf("8080", " 443 ", "http", "70000")
    for (input in inputs) {
        val result = parsePort(input)
        if (result.isSuccess) {
            println("'$input' -> port ${result.getOrNull()}")
        } else {
            println("'$input' -> error: ${result.exceptionOrNull()?.message}")
        }
    }

    val ports = inputs.map { parsePort(it).getOrDefault(80) }
    println(ports)

    val described = parsePort("22").fold(
        onSuccess = { "SSH port $it" },
        onFailure = { "failed: ${it.message}" },
    )
    println(described)
    println(parsePort("1000").map { it * 2 })
    println(parsePort("x").isFailure)
}
''',
            "output": "'8080' -> port 8080\n' 443 ' -> port 443\n'http' -> error: For input string: \"http\"\n'70000' -> error: Port out of range: 70000\n[8080, 443, 80, 80]\nSSH port 22\nSuccess(2000)\ntrue",
            "explain": r'''
- `runCatching` turns the block's value into `Success(port)` and any exception into a `Failure`.
- `" 443 "` is trimmed before conversion, so it succeeds.
- `"http"` fails inside `toInt()` (`NumberFormatException`); `"70000"` fails in `require`.
- `getOrDefault(80)` replaces each failure with 80.
- `fold` maps both cases to one `String`.
- `map { it * 2 }` transforms the success value; printing the result shows `Success(2000)`.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Using `require` for state and `check` for arguments.** The exception type tells the reader whose fault it was;
  use the matching function.
- **Building expensive messages eagerly.** Pass the message as a lambda (`require(ok) { "..." }`), not as a
  precomputed string.
- **Calling `getOrThrow()` everywhere**, which simply turns `Result` back into exceptions. Decide once where failures
  are handled.
- **Ignoring a `Result`.** A function returning `Result` that is called without inspecting the value silently drops
  errors.
- **Wrapping everything in `runCatching`**, including programming errors such as `IndexOutOfBoundsException` that
  should crash loudly during development.

## Key points

- `require` checks arguments (`IllegalArgumentException`), `check` checks state (`IllegalStateException`).
- `runCatching` returns a `Result`, which holds a value or an exception.
- `getOrDefault`, `getOrElse`, `map`, `fold` handle both cases without `try`/`catch`.
''',
    "links": [
        ("https://kotlinlang.org/api/core/kotlin-stdlib/", "Kotlin standard library API reference (kotlinlang.org)"),
    ],
}

L_FILES = {
    "title": "Reading and writing files",
    "minutes": 50,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- create, write, append, read and delete text files with `java.io.File` and Kotlin's extension functions,
- process large files line by line with `useLines` and `forEachLine`,
- write files efficiently with `bufferedWriter().use { }`,
- handle missing files and other I/O errors.

## The File class

Kotlin on the JVM uses Java's `java.io.File` to represent a path, plus convenient extension functions from the Kotlin
standard library (`kotlin.io`). A `File` object is only a **path**; creating it does not create or open anything.

```kotlin
import java.io.File

val file = File("notes.txt")            // relative to the working directory
val data = File("data", "scores.csv")   // data/scores.csv
```

A relative path is resolved against the **working directory** of the running program. In IntelliJ IDEA this is the
project folder by default; on the command line it is the folder where you typed `java -jar`.

| Member | Meaning |
|---|---|
| `exists()` | does the file or folder exist? |
| `isFile`, `isDirectory` | what kind of entry it is |
| `length()` | size in bytes |
| `name`, `extension`, `nameWithoutExtension` | parts of the name |
| `delete()` | deletes; returns `true` if it worked |
| `mkdirs()` | creates the folder and any missing parents |
| `listFiles()` | entries in a folder (or `null`) |

## Whole-file helpers

For small files (up to a few megabytes) the simplest functions read or write everything at once:

| Function | Effect |
|---|---|
| `writeText(text)` | create or **replace** the file with `text` |
| `appendText(text)` | add `text` at the end, creating the file if needed |
| `readText()` | the whole file as one `String` |
| `readLines()` | a `List<String>`, one element per line, without line breaks |
| `writeBytes`, `readBytes` | the same for binary data |

All of them use UTF-8 by default and close the file for you.

## Line by line: useLines and forEachLine

`readLines()` loads the entire file into memory. For large files (logs, exports) process one line at a time:

```kotlin
File("big.log").forEachLine { line -> /* ... */ }

val errorCount = File("big.log").useLines { lines ->
    lines.count { "ERROR" in it }
}
```

`useLines` gives you a lazy `Sequence<String>` (module 7) and **closes the file** when the block finishes, returning
the block's result. Do not let the sequence escape the block: call `toList()` inside it if you need a list afterwards.

## Writing with a buffered writer and use

When you write many pieces, open the file once and write through a `BufferedWriter`:

```kotlin
File("report.txt").bufferedWriter().use { out ->
    out.write("header\n")
    for (row in rows) out.write("$row\n")
}
```

`use` is the Kotlin equivalent of Java's try-with-resources: it calls `close()` when the block ends, **even if an
exception is thrown**. Closing flushes buffered data to disk; a writer that is never closed may leave the file empty
or truncated. `printWriter()` is an alternative with `println`. Readers work the same way: `bufferedReader().use { }`.

## Errors when working with files

I/O fails for reasons outside your program's control. The main exceptions (in `java.io`) are:

- `FileNotFoundException`: the file does not exist, is a directory, or cannot be opened. Its message contains the path
  and the operating-system reason, for example `nope/data.txt (No such file or directory)`.
- `IOException`: the general parent type (disk full, permission denied, device removed).
- `SecurityException`: a security manager refuses access (rare today).

Check `exists()` when a missing file is a normal situation (an optional configuration file), and catch the exception
when it really is an error. Either way, tell the user which file failed.

## Paths and the java.nio API

Modern Java also has `java.nio.file.Path` and `Files`, and Kotlin adds extensions for them in `kotlin.io.path`
(`Path("a.txt").readText()`, `writeText`, `listDirectoryEntries`). They work the same way as the `File` helpers shown
here; you will meet both in real projects.

## Parsing simple formats

Text formats such as CSV (comma-separated values) or `key=value` properties are easy to parse with `split`,
`trim`, `toIntOrNull` and destructuring. Real CSV can contain quoted commas; for such data use a library. For the
simple files in this course, splitting on commas is enough.
''',
    "code": [
        {
            "name": "Write, append, read and delete a file",
            "source": r'''
import java.io.File

fun main() {
    val file = File("notes.txt")
    file.writeText("first line\n")
    file.appendText("second line\n")
    file.appendText("third line\n")

    println("Exists: ${file.exists()}")
    println("Size: ${file.length()} bytes")

    val lines = file.readLines()
    println("Lines: ${lines.size}")
    lines.forEachIndexed { index, line -> println("${index + 1}: $line") }

    val words = file.readText().uppercase().split(Regex("\\s+")).filter { it.isNotEmpty() }
    println("Words: $words")

    println("Deleted: ${file.delete()}")
    println("Exists now: ${file.exists()}")
}
''',
            "output": "Exists: true\nSize: 34 bytes\nLines: 3\n1: first line\n2: second line\n3: third line\nWords: [FIRST, LINE, SECOND, LINE, THIRD, LINE]\nDeleted: true\nExists now: false",
            "explain": r'''
- `writeText` creates `notes.txt` (or replaces it); each `appendText` adds to the end.
- The file holds `"first line\n"` (11 bytes), `"second line\n"` (12) and `"third line\n"` (11): 34 bytes.
- `readLines()` returns three strings without the line breaks.
- `split(Regex("\\s+"))` splits on any run of whitespace; the final line break produces an empty string, which
  `filter` removes.
- `delete()` returns `true`, and afterwards `exists()` is `false`. Cleaning up temporary files keeps the working
  folder tidy.
''',
        },
        {
            "name": "Process a CSV file line by line and write a report",
            "source": r'''
import java.io.File

data class Score(val name: String, val subject: String, val score: Int)

fun main() {
    val scores = File("scores.csv").useLines { lines ->
        lines.drop(1)
            .filter { it.isNotBlank() }
            .map { line ->
                val (name, subject, score) = line.split(",")
                Score(name, subject, score.trim().toInt())
            }
            .toList()
    }
    println("Read ${scores.size} scores")

    val averages = scores.groupBy { it.name }
        .mapValues { (_, list) -> list.map { it.score }.average() }

    File("report.txt").bufferedWriter().use { out ->
        out.write("Student report\n")
        for ((name, avg) in averages) {
            out.write("$name: ${"%.1f".format(avg)}\n")
        }
    }

    File("report.txt").forEachLine { println(it) }
    File("report.txt").delete()
}
''',
            "extra_files": {
                "scores.csv": "name,subject,score\nAsha,Math,88\nRavi,Math,72\nAsha,Science,95\nMeena,Math,91\nRavi,Science,64\nMeena,Science,79\n",
            },
            "output": "Read 6 scores\nStudent report\nAsha: 91.5\nRavi: 68.0\nMeena: 85.0",
            "explain": r'''
- `useLines` opens `scores.csv`, hands over a lazy sequence of lines and closes the file afterwards.
- `drop(1)` skips the header row; destructuring `val (name, subject, score) = line.split(",")` takes the first three
  fields.
- `toList()` is called **inside** the block, while the file is still open.
- `groupBy` keeps names in first-appearance order (Asha, Ravi, Meena); `average()` gives 91.5, 68.0 and 85.0.
- `bufferedWriter().use` writes the report and closes (flushes) it; `forEachLine` prints it back.
''',
        },
        {
            "name": "Optional configuration file and a missing file",
            "source": r'''
import java.io.File
import java.io.FileNotFoundException

fun readConfig(path: String): Map<String, String> {
    val file = File(path)
    if (!file.exists()) {
        println("No $path, using defaults")
        return mapOf("theme" to "light", "fontSize" to "14")
    }
    return file.readLines()
        .map { it.trim() }
        .filter { it.isNotEmpty() && !it.startsWith("#") }
        .associate { line ->
            val (key, value) = line.split("=", limit = 2)
            key.trim() to value.trim()
        }
}

fun main() {
    println(readConfig("missing.properties"))

    File("app.properties").writeText("# settings\ntheme = dark\n\nfontSize=16\ntitle = A = B\n")
    println(readConfig("app.properties"))

    try {
        File("nope/data.txt").readText()
    } catch (e: FileNotFoundException) {
        println("FileNotFoundException: ${e.message}")
    }
    File("app.properties").delete()
}
''',
            "output": "No missing.properties, using defaults\n{theme=light, fontSize=14}\n{theme=dark, fontSize=16, title=A = B}\nFileNotFoundException: nope/data.txt (No such file or directory)",
            "explain": r'''
- A missing optional file is a normal case, so `readConfig` checks `exists()` and returns defaults.
- Comment lines (`#`) and blank lines are filtered out; `split("=", limit = 2)` splits only at the first `=`, so
  `title = A = B` keeps `A = B` as the value.
- `associate` builds a map from `key to value` pairs, keeping file order.
- Reading a file in a folder that does not exist throws `FileNotFoundException`; on Linux and macOS the message is the
  path plus `(No such file or directory)`. On Windows the reason text differs
  (`The system cannot find the path specified`).
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Forgetting to close a writer.** Without `use` (or `close()`), buffered data may never reach the disk.
- **Letting the sequence escape `useLines`**: `val lines = file.useLines { it }` returns a sequence over a closed
  file. Convert or aggregate inside the block.
- **Using `writeText` when you meant `appendText`**, which silently replaces the existing content.
- **Assuming the working directory.** A relative path that works in the IDE may fail from the terminal. Print
  `File(".").absolutePath` when in doubt.
- **Reading huge files with `readText`/`readLines`**, which loads everything into memory.
- **Hard-coding `\` path separators.** Use `File(parent, child)` or `/`, which Java accepts on Windows too.

## Key points

- `File` is a path; `writeText`, `appendText`, `readText` and `readLines` handle small files in one call.
- `useLines` and `forEachLine` process large files line by line; `bufferedWriter().use { }` writes efficiently and
  closes automatically.
- Handle missing files with `exists()` when it is normal, or catch `FileNotFoundException`/`IOException`.
''',
    "links": [
        ("https://kotlinlang.org/docs/read-standard-input.html", "Read standard input (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/java-interop.html", "Calling Java from Kotlin (kotlinlang.org)"),
    ],
}

L_PRACTICE = {
    "title": "Practice: exceptions and files",
    "minutes": 60,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- recover from invalid input without stopping the program,
- read, analyse and write text files,
- design a reusable error-handling helper,
- spot common exception-handling and file-handling bugs.

## Exercise 1 (beginner): sum the valid numbers

Write `sumValid(items: List<String>): Pair<Int, List<String>>` that adds every item that is a whole number (after
trimming spaces) and collects the items that are not. Use `try`/`catch` (then try a second version with
`toIntOrNull`). Test it with `listOf("10", "x", " 5", "3.5", "-2")`.

## Exercise 2 (intermediate): word frequencies

Read `text.txt`, count how many times each word occurs (ignoring case) and print the total number of words, the number
of distinct words and the three most frequent words. Break ties alphabetically.

## Exercise 3 (advanced): retry helper

Write a generic function `retry(times: Int, block: (attempt: Int) -> T): T` that calls `block` up to `times` times.
If the block throws a `TransientException` (your own class), print the attempt number and the message and try again.
If all attempts fail, throw `IllegalStateException("Gave up after N attempts")` with the last exception as its
**cause**. Other exceptions must not be retried.

## Exercise 4 (debugging): find the problems

```kotlin
import java.io.File

fun loadTotals(path: String): Int {
    var total = 0
    try {
        val writer = File("log.txt").bufferedWriter()
        for (line in File(path).readLines()) {
            writer.write("read $line\n")
            total += line.toInt()
        }
    } catch (e: Exception) {
    } catch (e: NumberFormatException) {
        println("bad number")
    }
    return total
}
```

What is wrong:

1. `catch (e: Exception)` comes first, so the `NumberFormatException` handler can never run (any number format
   problem is caught by the general handler).
2. The general handler is **empty**: a missing input file or a bad number is silently ignored and the function
   returns a partial total as if everything were fine.
3. The writer is never closed. Its buffer may never be flushed, so `log.txt` can stay empty. Use
   `bufferedWriter().use { writer -> ... }`.
4. One bad line aborts the whole loop. Handling the error *per line* (inside the loop, or with `toIntOrNull`) lets the
   function skip the bad line and continue.

## Exercise 5 (real-world scenario): log analyser

An operations team gives you `app.log` with lines of the form `date time LEVEL message`. Some lines are corrupted.
Count valid entries and corrupted lines, count entries per level, and write `errors.txt` with each distinct `ERROR`
message and how often it occurred. Print `errors.txt` and delete it at the end.

## Solutions
''',
    "code": [
        {
            "name": "Solution 1: sum the valid numbers",
            "source": r'''
fun sumValid(items: List<String>): Pair<Int, List<String>> {
    var total = 0
    val rejected = mutableListOf<String>()
    for (item in items) {
        try {
            total += item.trim().toInt()
        } catch (e: NumberFormatException) {
            rejected += item
        }
    }
    return total to rejected
}

fun sumValidNoExceptions(items: List<String>): Int =
    items.mapNotNull { it.trim().toIntOrNull() }.sum()

fun main() {
    val items = listOf("10", "x", " 5", "3.5", "-2")
    val (total, rejected) = sumValid(items)
    println("Total: $total")
    println("Rejected: $rejected")
    println("Same total without exceptions: ${sumValidNoExceptions(items)}")
}
''',
            "output": "Total: 13\nRejected: [x, 3.5]\nSame total without exceptions: 13",
            "explain": r'''
- `"x"` and `"3.5"` are not whole numbers, so `toInt()` throws and they are collected; 10 + 5 - 2 = 13.
- The second version uses `toIntOrNull` with `mapNotNull`: shorter, and no exceptions for an expected case.
''',
        },
        {
            "name": "Solution 2: word frequencies",
            "source": r'''
import java.io.File

fun main() {
    val words = File("text.txt").readText()
        .lowercase()
        .split(Regex("\\s+"))
        .filter { it.isNotEmpty() }
    val counts = words.groupingBy { it }.eachCount()

    println("Words: ${words.size}")
    println("Distinct: ${counts.size}")
    println("Top 3:")
    counts.entries
        .sortedWith(compareByDescending<Map.Entry<String, Int>> { it.value }.thenBy { it.key })
        .take(3)
        .forEach { println("${it.key} ${it.value}") }
}
''',
            "extra_files": {"text.txt": "the quick brown fox\njumps over the lazy dog\nThe dog sleeps\n"},
            "output": "Words: 12\nDistinct: 9\nTop 3:\nthe 3\ndog 2\nbrown 1",
            "explain": r'''
- After `lowercase()`, `The` and `the` are the same word, so `the` occurs 3 times and `dog` twice.
- `groupingBy { it }.eachCount()` builds a `Map<String, Int>` of counts.
- The comparator sorts by count (descending), then alphabetically, so among the words seen once `brown` comes first.
''',
        },
        {
            "name": "Solution 3: retry helper",
            "source": r'''
class TransientException(message: String) : Exception(message)

fun <T> retry(times: Int, block: (attempt: Int) -> T): T {
    var lastError: Exception? = null
    for (attempt in 1..times) {
        try {
            return block(attempt)
        } catch (e: TransientException) {
            println("Attempt $attempt failed: ${e.message}")
            lastError = e
        }
    }
    throw IllegalStateException("Gave up after $times attempts", lastError)
}

fun main() {
    val result = retry(3) { attempt ->
        if (attempt < 3) throw TransientException("server busy")
        "data on attempt $attempt"
    }
    println(result)

    try {
        retry<String>(2) { throw TransientException("timeout") }
    } catch (e: IllegalStateException) {
        println("${e.message}; cause: ${e.cause?.message}")
    }
}
''',
            "output": "Attempt 1 failed: server busy\nAttempt 2 failed: server busy\ndata on attempt 3\nAttempt 1 failed: timeout\nAttempt 2 failed: timeout\nGave up after 2 attempts; cause: timeout",
            "explain": r'''
- `return block(attempt)` leaves the function as soon as one attempt succeeds.
- Only `TransientException` is caught; any other exception propagates immediately, which is what you want for
  programming errors.
- The final exception carries the last failure as its `cause`, so no information is lost.
- `retry<String>(2) { ... }` names the type argument explicitly because the lambda only throws and gives the compiler
  nothing to infer from.
''',
        },
        {
            "name": "Solution 5: log analyser",
            "source": r'''
import java.io.File

data class LogEntry(val date: String, val time: String, val level: String, val message: String)

fun parse(line: String): LogEntry? {
    val parts = line.split(" ", limit = 4)
    if (parts.size < 4) return null
    return LogEntry(parts[0], parts[1], parts[2], parts[3])
}

fun main() {
    var malformed = 0
    val entries = mutableListOf<LogEntry>()
    File("app.log").forEachLine { line ->
        val entry = parse(line)
        if (entry == null) {
            malformed++
        } else {
            entries.add(entry)
        }
    }
    val levels = entries.groupingBy { it.level }.eachCount()
    println("Entries: ${entries.size}, malformed: $malformed")
    println("By level: $levels")

    val errors = entries.filter { it.level == "ERROR" }
        .groupingBy { it.message }
        .eachCount()
    File("errors.txt").bufferedWriter().use { out ->
        for ((message, count) in errors) out.write("$count x $message\n")
    }
    println("errors.txt:")
    print(File("errors.txt").readText())
    File("errors.txt").delete()
}
''',
            "extra_files": {
                "app.log": "2026-03-01 10:00:01 INFO Server started\n2026-03-01 10:02:15 ERROR Database timeout\n2026-03-01 10:03:00 WARN Slow response\n2026-03-01 10:05:42 ERROR Database timeout\nbroken line\n2026-03-01 10:07:10 ERROR Disk full\n2026-03-01 10:08:00 INFO Request served\n",
            },
            "output": "Entries: 6, malformed: 1\nBy level: {INFO=2, ERROR=3, WARN=1}\nerrors.txt:\n2 x Database timeout\n1 x Disk full",
            "explain": r'''
- `split(" ", limit = 4)` splits into at most four parts, so the message keeps its spaces.
- `broken line` has only two parts and is counted as malformed instead of crashing the program.
- `groupingBy { it.level }.eachCount()` keeps levels in first-appearance order: INFO, ERROR, WARN.
- `print` (not `println`) is used for the file content because it already ends with a line break.
''',
        },
    ],
}

QUIZ = {
    "title": "Quiz: exception handling and file handling",
    "minutes": 20,
    "body": r'''
## Learning objectives

This quiz checks that you can:

- predict which `catch` and `finally` blocks run,
- choose between `require`, `check`, `null` and `Result`,
- use the file functions correctly and safely.
''',
    "quiz": [
        {"type": "output", "q": "What does this program print?",
         "code": 'fun main() {\n    val r = try {\n        "7x".toInt()\n    } catch (e: NumberFormatException) {\n        -1\n    } finally {\n        println("finally")\n    }\n    println(r)\n}',
         "answer": "finally\n-1",
         "explain": "The `catch` block supplies the value -1; `finally` runs before the assignment completes but does not change the value."},
        {"type": "mcq", "q": "Which exception does `require(x > 0)` throw when `x` is 0?",
         "options": ["IllegalStateException", "IllegalArgumentException", "ArithmeticException", "AssertionError"], "answer": 1,
         "explain": "`require` checks arguments and throws `IllegalArgumentException`; `check` throws `IllegalStateException`."},
        {"type": "debug", "q": "Why is the second handler never used?",
         "code": 'try {\n    risky()\n} catch (e: Exception) {\n    println("error")\n} catch (e: java.io.IOException) {\n    println("io error")\n}',
         "answer": "The general `Exception` handler comes first and matches every IOException; put the IOException handler first.",
         "explain": "Catch blocks are tested top to bottom and the first match wins."},
        {"type": "truefalse", "q": "Kotlin forces you to catch or declare `IOException`, like Java does.", "answer": False,
         "explain": "Kotlin has no checked exceptions. `@Throws` exists only for Java interoperability."},
        {"type": "multi", "q": "Which calls close the file automatically? (choose all)",
         "options": ["File(p).readText()", "File(p).useLines { it.count() }", "val w = File(p).bufferedWriter(); w.write(\"x\")", "File(p).bufferedWriter().use { it.write(\"x\") }"],
         "answer": [0, 1, 3],
         "explain": "The whole-file helpers, `useLines` and `use` close the file. A writer obtained without `use` must be closed manually."},
        {"type": "fill", "q": "Complete: `val n = text.______()` returns `null` instead of throwing when `text` is not a whole number.",
         "answer": "toIntOrNull",
         "explain": "`toIntOrNull` is the non-throwing variant of `toInt`."},
        {"type": "output", "q": "What is printed?",
         "code": 'fun main() {\n    val r = runCatching { 10 / 0 }\n    println(r.isFailure)\n    println(r.getOrDefault(-1))\n    println(runCatching { 6 / 2 }.map { it + 1 })\n}',
         "answer": "true\n-1\nSuccess(4)",
         "explain": "Integer division by zero throws inside `runCatching`, producing a failure; `map` transforms the success value 3 into 4."},
        {"type": "mcq", "q": "What is the type of the expression `throw IllegalStateException()`?",
         "options": ["Unit", "Any", "Nothing", "Throwable"], "answer": 2,
         "explain": "`throw` never completes normally, so its type is `Nothing`, which fits anywhere (for example after `?:`)."},
        {"type": "short", "q": "Why is `File(\"big.log\").readLines()` a poor choice for a 5 GB log file, and what should you use instead?",
         "answer": "It loads every line into memory at once; use `useLines` or `forEachLine` to process one line at a time.",
         "explain": "Sequence-based reading keeps memory use constant regardless of file size."},
        {"type": "truefalse", "q": "`appendText` replaces the existing content of a file.", "answer": False,
         "explain": "`appendText` adds to the end; `writeText` replaces the content."},
    ],
}

ASSIGNMENT = {
    "title": "Assignment: CSV expense importer",
    "minutes": 90,
    "body": r'''
## Learning objectives

This assignment checks that you can:

- read and validate a CSV file line by line,
- report invalid rows with custom exceptions without stopping the import,
- aggregate data and write a formatted report file with `use`.
''',
    "assignment": {
        "title": "CSV expense importer",
        "brief": r'''
A personal-finance app imports bank exports in CSV format (`date,category,amount`). Real exports contain mistakes:
missing categories, text where a number should be, negative or zero amounts. Write an importer that reads
`expenses.csv`, imports every valid row, rejects invalid rows with the line number and reason, and writes
`summary.txt` with the total per category (largest first), the grand total and the list of rejected rows. Print the
summary and delete the file at the end. If `expenses.csv` does not exist, print a clear message and stop.
''',
        "requirements": [
            "Define `data class Expense(date, category, amount: Double)`.",
            "Define `class InvalidRowException(lineNumber: Int, reason: String)` whose message is `line N: reason`.",
            "`parseRow` throws `InvalidRowException` for a wrong field count, an empty category, an amount that is not a number, and an amount that is not positive.",
            "Read the file with `useLines` (not `readLines`), skip the header and blank lines, and count line numbers from 1.",
            "Catch `InvalidRowException` per row so one bad row never stops the import.",
            "Totals per category sorted from largest to smallest, formatted with two decimals in aligned columns.",
            "Write the report with `bufferedWriter().use`, then print it and delete it.",
            "Handle a missing input file with a message instead of a crash.",
        ],
        "rubric": [
            ("Program compiles and produces the correct summary for the sample file", 20),
            ("Validation rules complete, with clear reasons and line numbers", 20),
            ("Custom exception used correctly; bad rows do not stop the import", 15),
            ("File read lazily with useLines; writer closed with use", 15),
            ("Correct aggregation, sorting and two-decimal formatting", 15),
            ("Missing input file handled gracefully", 5),
            ("Code quality: small functions, naming, no swallowed exceptions", 10),
        ],
        "hints": [
            "`toDoubleOrNull()` combined with `?: throw ...` turns a bad amount into your own exception.",
            "Inside `forEachIndexed` on the sequence, `return@forEachIndexed` skips the header.",
            "`\"%10.2f\".format(x)` right-aligns a number in 10 characters with two decimals.",
        ],
        "solution": {
            "name": "CSV expense importer",
            "source": r'''
import java.io.File

data class Expense(val date: String, val category: String, val amount: Double)

class InvalidRowException(lineNumber: Int, reason: String) : Exception("line $lineNumber: $reason")

fun parseRow(lineNumber: Int, line: String): Expense {
    val parts = line.split(",").map { it.trim() }
    if (parts.size != 3) throw InvalidRowException(lineNumber, "expected 3 fields, found ${parts.size}")
    val (date, category, amountText) = parts
    if (category.isEmpty()) throw InvalidRowException(lineNumber, "missing category")
    val amount = amountText.toDoubleOrNull()
        ?: throw InvalidRowException(lineNumber, "invalid amount '$amountText'")
    if (amount <= 0) throw InvalidRowException(lineNumber, "amount must be positive")
    return Expense(date, category, amount)
}

fun importExpenses(path: String): Pair<List<Expense>, List<String>> {
    val expenses = mutableListOf<Expense>()
    val errors = mutableListOf<String>()
    File(path).useLines { lines ->
        lines.forEachIndexed { index, line ->
            val lineNumber = index + 1
            if (lineNumber == 1 || line.isBlank()) return@forEachIndexed
            try {
                expenses.add(parseRow(lineNumber, line))
            } catch (e: InvalidRowException) {
                errors.add(e.message ?: "line $lineNumber: unknown error")
            }
        }
    }
    return expenses to errors
}

fun main() {
    val source = "expenses.csv"
    if (!File(source).exists()) {
        println("File $source not found")
        return
    }
    val (expenses, errors) = importExpenses(source)
    val totals = expenses.groupBy { it.category }
        .mapValues { (_, list) -> list.sumOf { it.amount } }
        .entries
        .sortedByDescending { it.value }

    File("summary.txt").bufferedWriter().use { out ->
        out.write("Imported: ${expenses.size}, rejected: ${errors.size}\n")
        for ((category, total) in totals) {
            out.write(category.padEnd(10) + "%10.2f".format(total) + "\n")
        }
        out.write("TOTAL".padEnd(10) + "%10.2f".format(expenses.sumOf { it.amount }) + "\n")
        for (error in errors) out.write("Rejected $error\n")
    }
    print(File("summary.txt").readText())
    File("summary.txt").delete()
}
''',
            "extra_files": {
                "expenses.csv": "date,category,amount\n2026-01-03,Food,250.50\n2026-01-04,Transport,120\n2026-01-05,Food,abc\n2026-01-07,Rent,15000\n2026-01-09,Food,99.50\n2026-01-10,,300\n2026-01-12,Transport,80\n",
            },
            "output": "Imported: 5, rejected: 2\nRent        15000.00\nFood          350.00\nTransport     200.00\nTOTAL       15550.00\nRejected line 4: invalid amount 'abc'\nRejected line 7: missing category",
            "explain": r'''
- Line 4 has `abc` as the amount and line 7 an empty category; both are reported with their line numbers while the
  other five rows are imported.
- Food is 250.50 + 99.50 = 350.00, Transport 120 + 80 = 200.00, Rent 15000.00; sorted descending, Rent comes first.
- `padEnd(10)` and `%10.2f` produce two aligned 10-character columns.
- `useLines` and `use` guarantee that both files are closed.
''',
        },
    },
}

MODULE = {
    "title": "Exception Handling and File Handling",
    "description": "Handling runtime errors with try/catch/finally, custom exceptions, require/check and Result, and reading and writing text files safely.",
    "sections": [
        {"title": "Concepts", "description": "Exceptions, preconditions, Result, and file input/output.",
         "lessons": [L_EXCEPTIONS, L_RESULT, L_FILES]},
        {"title": "Practice", "description": "Graded exercises with solutions.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and programming assignment.", "lessons": [QUIZ, ASSIGNMENT]},
    ],
}
