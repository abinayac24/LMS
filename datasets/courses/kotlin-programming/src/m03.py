"""Module 3: Null Safety."""

L_NULLABLE = {
    "title": "Nullable types and safe calls",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain the "billion-dollar mistake" and how Kotlin's type system addresses it,
- declare nullable types with `?` and explain why non-null types cannot hold `null`,
- use the safe-call operator `?.` and chains of safe calls,
- run code only for non-null values with `?.let`, and work with nullable values in collections.

## The problem: null references

Many languages allow any reference to be `null`, meaning "no object". Calling a method on a `null` reference
crashes the program with a `NullPointerException` (NPE). Tony Hoare, who introduced null references in 1965, later
called them his "billion-dollar mistake" because of the countless crashes they caused.

Kotlin's answer is to make nullability part of the **type**. The compiler then knows which values can be missing
and forces you to handle that case before the program runs.

## Non-null and nullable types

| Type | Can hold `null`? | Example |
|---|---|---|
| `String` | no | `val name: String = "Ana"` |
| `String?` | yes | `var nickname: String? = null` |
| `Int` | no | `val age: Int = 30` |
| `Int?` | yes | `val parsed: Int? = "x".toIntOrNull()` |

Every type has a nullable version written with a trailing `?`. A non-null type is a guarantee: a `String` variable
**always** contains a string, so you can call `name.length` without any check.

```kotlin
var name: String = "Ana"
// name = null             // error: Null cannot be a value of a non-null type String

var nickname: String? = "Sam"
nickname = null            // fine
// println(nickname.length)  // error: Only safe (?.) or non-null asserted (!!.) calls are allowed
```

The compiler refuses `nickname.length` because `nickname` might be `null`. You must say what should happen in that
case. A non-null value can always be used where a nullable one is expected (`String` is a subtype of `String?`),
but not the other way round.

## Where nulls come from

Even in pure Kotlin code you meet nullable values constantly:

| Source | Returns |
|---|---|
| `"42".toIntOrNull()` | `Int?`: `null` if the text is not a number |
| `readlnOrNull()` | `String?`: `null` at the end of input |
| `map["key"]` | `V?`: `null` if the key is missing |
| `list.firstOrNull()`, `list.maxOrNull()` | `T?`: `null` for an empty list |
| `list.getOrNull(5)` | `T?`: `null` if the index is out of range |
| Java methods | platform types (see below) |

The `...OrNull` naming convention tells you a function returns `null` instead of throwing an exception.

## The safe-call operator ?.

`a?.b` means: if `a` is not null, evaluate `a.b`; otherwise the whole expression is `null`. The result is always
nullable:

```kotlin
val nickname: String? = null
val length: Int? = nickname?.length   // null, no crash
```

### Safe-call chains

Safe calls can be chained. The first `null` short-circuits the rest of the chain:

```kotlin
val city: String? = customer?.address?.city
```

If `customer` is `null` or its `address` is `null`, `city` is `null`. Without safe calls you would need a nested
`if` for every level.

Safe calls also work on the left of an assignment: `person?.email = "x@y.z"` assigns only if `person` is not null.

## Running code only for non-null values: ?.let

`let` is a function that runs a block with the value as `it`. Combined with a safe call, the block runs **only if
the value is not null**, and inside the block `it` has the non-null type:

```kotlin
email?.let { sendTo(it) }
```

This is the idiomatic way to say "if there is a value, do something with it". Module 6 covers `let` and the other
scope functions in depth.

## Nullable values in collections

`List<Int?>` is a list whose *elements* may be null; `List<Int>?` is a list that may itself be missing. Useful
functions:

- `filterNotNull()` turns a `List<T?>` into a `List<T>` by dropping the nulls,
- `mapNotNull { ... }` transforms elements and drops `null` results,
- `count { it == null }` counts the missing values.

## Platform types from Java

When Kotlin calls Java code, the compiler does not know whether a Java method can return null. Such values have a
**platform type**, shown as `String!` in the IDE. You may treat them as nullable or non-null; if you treat one as
non-null and it is actually null, you get an exception at the point of use. When in doubt, declare the variable
with a nullable type: `val home: String? = System.getenv("HOME")`.
''',
    "code": [
        {
            "name": "Nullable variables, safe calls and toIntOrNull",
            "source": r'''
fun main() {
    var nickname: String? = "Sam"
    println(nickname?.length)
    nickname = null
    println(nickname?.length)
    println(nickname?.uppercase())

    val inputs = listOf("12", "abc", "7")
    for (text in inputs) {
        val number: Int? = text.toIntOrNull()
        println("'$text' -> $number")
    }
}
''',
            "output": "3\nnull\nnull\n'12' -> 12\n'abc' -> null\n'7' -> 7",
            "explain": r'''
- `String?` allows `null`; `nickname?.length` is 3 while the value is `"Sam"`.
- After `nickname = null`, both safe calls produce `null` instead of crashing; printing `null` shows the word
  `null`.
- `toIntOrNull()` returns an `Int?`: a number for valid text and `null` for `"abc"`.
''',
        },
        {
            "name": "Safe-call chains and ?.let",
            "source": r'''
class Address(val city: String?)
class Customer(val name: String, val address: Address?)

fun main() {
    val customers = listOf(
        Customer("Anil", Address("Delhi")),
        Customer("Bea", Address(null)),
        Customer("Chen", null),
    )
    for (c in customers) {
        val city: String? = c.address?.city
        println("${c.name}: ${city?.uppercase()}")
    }

    val email: String? = "dev@example.com"
    email?.let {
        println("Sending to $it (${it.length} characters)")
    }
    val missing: String? = listOf("a", "b").getOrNull(5)
    missing?.let { println("Never printed: $it") }
    println("Done")
}
''',
            "output": "Anil: DELHI\nBea: null\nChen: null\nSending to dev@example.com (15 characters)\nDone",
            "explain": r'''
- The two small classes (module 8 explains classes) model a customer whose address, and whose address's city,
  may be missing.
- `c.address?.city` stops at the first `null`: Bea has an address without a city, Chen has no address at all.
- `city?.uppercase()` is only evaluated when `city` is not null.
- `email?.let { ... }` runs the block because `email` holds a value; inside, `it` is a non-null `String`.
- `getOrNull(5)` on a two-element list returns `null`, so the second `let` block is skipped.
''',
        },
        {
            "name": "Nullable elements in a list",
            "source": r'''
fun main() {
    val readings: List<Int?> = listOf(21, null, 23, null, 19)
    val valid: List<Int> = readings.filterNotNull()
    println("Valid readings: $valid")
    println("Missing: ${readings.count { it == null }}")
    println("Average: ${valid.sum() / valid.size}")

    val words = listOf("3", "x", "10", "", "4")
    val numbers = words.mapNotNull { it.toIntOrNull() }
    println("Parsed numbers: $numbers")

    val names: List<String>? = null
    println("Names count: ${names?.size}")
    println("First reading: ${readings.firstOrNull()}")
    println("Empty max: ${emptyList<Int>().maxOrNull()}")
}
''',
            "output": "Valid readings: [21, 23, 19]\nMissing: 2\nAverage: 21\nParsed numbers: [3, 10, 4]\nNames count: null\nFirst reading: 21\nEmpty max: null",
            "explain": r'''
- `List<Int?>` may contain nulls; `filterNotNull()` returns a `List<Int>` without them.
- `count { it == null }` counts elements for which the condition holds (lambdas are explained in module 6).
- The sum of 21, 23 and 19 is 63; integer division by 3 gives 21.
- `mapNotNull` parses every word and drops the ones that are not numbers (`"x"` and the empty string).
- `names` is a nullable *list*, so its size is read with a safe call.
- `firstOrNull()` and `maxOrNull()` return `null` instead of throwing when there is nothing to return.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Making everything nullable "just in case".** Each `?` forces callers to handle `null`. Use nullable types only
  for values that can really be absent.
- **Forgetting that `?.` produces a nullable result.** `val n: Int = s?.length` does not compile; the result is
  `Int?`. The next lesson shows how to supply a default with `?:`.
- **Confusing `List<String?>` with `List<String>?`.** The position of `?` decides whether the elements or the list
  itself may be null.
- **Trusting Java return values blindly.** A platform type used as non-null crashes at run time if Java returns
  `null`.
- **Printing a nullable value and seeing `null` in user-facing text.** Provide a default or a message instead.

## Key points

- `T` cannot hold `null`; `T?` can. The compiler enforces the difference.
- `a?.b` evaluates to `null` instead of crashing when `a` is null, and chains short-circuit.
- `value?.let { ... }` runs code only for non-null values.
- `filterNotNull`, `mapNotNull` and the `...OrNull` functions handle missing values without exceptions.
''',
    "links": [
        ("https://kotlinlang.org/docs/null-safety.html", "Null safety (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/kotlin-tour-null-safety.html", "Kotlin tour: null safety (kotlinlang.org)"),
    ],
}

L_ELVIS = {
    "title": "Elvis operator, not-null assertion and smart casts",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- supply default values with the Elvis operator `?:`,
- use `?:` with `return` and `throw` for early exits,
- explain what `!!` does and why it should be rare,
- rely on smart casts after null checks and `is` checks, and use the safe cast `as?`.

## The Elvis operator ?:

`a ?: b` evaluates to `a` if `a` is not null, otherwise to `b`. (Tilt your head to the left: `?:` looks like Elvis
Presley's hairstyle.) It turns a nullable value into a non-null one:

```kotlin
val displayName: String = nickname ?: "Guest"
val length: Int = nickname?.length ?: 0
```

The right side is evaluated **only** when the left side is null, so it can be an expensive call or even a jump.

### Elvis with return and throw

`return` and `throw` are expressions in Kotlin, so they can appear on the right of `?:`. This gives a compact way to
leave a function early when a value is missing:

```kotlin
fun parsePort(text: String?): Int {
    val port = text?.toIntOrNull() ?: return 8080   // default port on missing or invalid input
    return port
}

fun requireAge(text: String): Int =
    text.toIntOrNull() ?: throw IllegalArgumentException("Not a number: $text")
```

After such a line, the variable is non-null for the rest of the function.

## The not-null assertion !!

`a!!` converts a nullable value to a non-null one, **throwing a `NullPointerException` if it is null**. It tells the
compiler "trust me, this is never null". When you are wrong, the program crashes exactly as it would in Java.

Use `!!` only when a `null` truly indicates a programming error and you prefer an immediate crash to silently wrong
behaviour. In everyday code, prefer `?.`, `?:`, an `if` check or `requireNotNull(value) { "message" }`, which throws
an exception with a helpful message (module 12). Several `!!` in a row (`a!!.b!!.c`) make it impossible to tell
from the stack trace which value was null.

## Smart casts

The compiler tracks checks you have already made. After `if (x != null)`, inside the `if` block `x` is treated as
non-null, with no extra syntax. This is a **smart cast**:

```kotlin
fun describe(text: String?) {
    if (text == null) {
        println("No text")
        return
    }
    println(text.length)   // smart cast: text is String here
}
```

Smart casts also work:

- after `&&` and `||`: `if (s != null && s.length > 2)`,
- after `is` type checks: `if (value is String) value.length`,
- in `when` branches (module 4).

They work for local `val`s and local `var`s that are not modified between the check and the use. They do **not**
work for mutable properties of classes (`var` properties) that another piece of code could change in between; for
those, copy the value into a local `val` first or use `?.let`.

## Safe casts: as?

`value as String` casts and throws `ClassCastException` if the value is not a `String`. The **safe cast**
`value as? String` returns `null` instead, which combines nicely with `?:`:

```kotlin
val count = (input as? Int) ?: 0
```

## Choosing a tool

| Situation | Tool |
|---|---|
| Use a default when missing | `value ?: default` |
| Call something only if present | `value?.call()` or `value?.let { ... }` |
| Leave the function when missing | `val v = value ?: return` |
| Missing value is an input error | `value ?: throw IllegalArgumentException("...")` |
| Missing value is a bug in your code | `requireNotNull`/`checkNotNull` with a message, or `!!` |
| Value may be of another type | `value as? Type` |
''',
    "code": [
        {
            "name": "Elvis defaults, early return and throw",
            "source": r'''
fun displayName(name: String?): String = name ?: "Guest"

fun parsePort(text: String?): Int {
    val port = text?.toIntOrNull() ?: return 8080
    return port
}

fun requireAge(text: String): Int =
    text.toIntOrNull() ?: throw IllegalArgumentException("Not a number: $text")

fun main() {
    println(displayName("Priya"))
    println(displayName(null))
    println(parsePort("9000"))
    println(parsePort("abc"))
    println(parsePort(null))

    val nickname: String? = null
    val length: Int = nickname?.length ?: 0
    println("Length: $length")

    println(requireAge("34"))
    try {
        requireAge("x")
    } catch (e: IllegalArgumentException) {
        println("Error: ${e.message}")
    }
}
''',
            "output": "Priya\nGuest\n9000\n8080\n8080\nLength: 0\n34\nError: Not a number: x",
            "explain": r'''
- `name ?: "Guest"` returns the name when present, otherwise the default.
- In `parsePort`, both a missing text and an invalid number make the left side `null`, so the function returns
  8080 immediately. After that line `port` is a non-null `Int`.
- `nickname?.length ?: 0` combines a safe call with a default to obtain a plain `Int`.
- `requireAge("x")` throws; `try`/`catch` (module 12) catches the exception and prints its message.
''',
        },
        {
            "name": "Smart casts and safe casts",
            "source": r'''
fun describe(text: String?) {
    if (text == null) {
        println("No text")
        return
    }
    println("Text of length ${text.length}")
}

fun lengthOrZero(value: Any): Int {
    if (value is String) return value.length
    return 0
}

fun main() {
    describe(null)
    describe("Kotlin")

    val s: String? = "abc"
    if (s != null && s.length > 2) {
        println("Long enough: $s")
    }

    println(lengthOrZero("hello"))
    println(lengthOrZero(42))

    val value: Any = "cast me"
    val asString: String? = value as? String
    val asInt: Int? = value as? Int
    println("$asString / $asInt")
    println((value as? Int) ?: -1)
}
''',
            "output": "No text\nText of length 6\nLong enough: abc\n5\n0\ncast me / null\n-1",
            "explain": r'''
- After `if (text == null) return`, the compiler knows `text` is a `String`, so `text.length` compiles.
- In `s != null && s.length > 2`, the right side runs only when the left side is true, so `s` is smart-cast.
- `value is String` checks the type; in the `return` that follows, `value` is treated as a `String`.
- `as? String` succeeds and gives the string; `as? Int` fails and gives `null` instead of throwing.
- `(value as? Int) ?: -1` falls back to -1.
''',
        },
        {
            "name": "What !! does when the value is null",
            "source": r'''
fun main() {
    val config: Map<String, String> = mapOf("host" to "localhost")
    val host: String = config["host"]!!
    println("Host: $host")
    val port: String = config["port"]!!
    println("Port: $port")
}
''',
            "output": "Host: localhost\nException in thread \"main\" java.lang.NullPointerException",
            "check": "lines",
            "expect_fail": True,
            "explain": r'''
- `config["host"]` has type `String?`; `!!` converts it to `String` because the key exists.
- `config["port"]` is `null`, so `!!` throws a `NullPointerException` and the program stops: `Port:` is never
  printed. The JVM then prints the exception and a stack trace (only the first line is shown above).
- A better version: `val port = config["port"] ?: "8080"`, or
  `requireNotNull(config["port"]) { "port is not configured" }` for a clear message.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Sprinkling `!!` to silence the compiler.** Every `!!` is a potential crash. Ask what should really happen when
  the value is missing.
- **Using `?:` with the wrong precedence**: `a?.length ?: 0 + 1` means `a?.length ?: (0 + 1)`. Add parentheses
  when mixing `?:` with arithmetic.
- **Expecting a smart cast on a class `var` property**: the compiler refuses because the property could change
  between the check and the use. Copy it to a local `val` first.
- **Using `as` instead of `as?`** for values whose type you are not sure about: `as` throws
  `ClassCastException`.
- **Writing `if (x != null) x else default`** where `x ?: default` says the same thing more clearly.

## Key points

- `a ?: b` supplies a default; the right side may be `return` or `throw`.
- `a!!` throws `NullPointerException` for `null`; use it rarely.
- After `!= null` or `is` checks, the compiler smart-casts local values automatically.
- `as?` casts safely and returns `null` on failure.
''',
    "links": [
        ("https://kotlinlang.org/docs/null-safety.html", "Null safety: Elvis operator and !! (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/typecasts.html", "Type checks and casts (kotlinlang.org)"),
    ],
}

L_PRACTICE = {
    "title": "Practice: null safety",
    "minutes": 50,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- replace unsafe code with safe calls, Elvis defaults and smart casts,
- parse untrusted text input without crashing,
- spot and remove unnecessary `!!` operators.

## Exercise 1 (beginner): greeting with a default

Write `greet(name: String?)` that prints `Hello, <name>!` or `Hello, stranger!` when the name is null **or blank**
(only spaces). Test it with `"Mia"`, `null` and `"   "`.

## Exercise 2 (intermediate): total of valid numbers

Given the list `listOf("10", "seven", null, "25", "", "5")` of type `List<String?>`, print how many entries are
valid whole numbers, their total, and the invalid entries.

## Exercise 3 (advanced): nested optional data

Model `settings` as a `Map<String, Map<String, String>?>`, for example a `"display"` section with a `"theme"` key.
Write a function that returns the value of a section/key pair or a default, using only safe calls and `?:`.
Test a present key, a missing key, a missing section and a section that is explicitly `null`.

## Exercise 4 (debugging): crash on missing data

This program crashes for some users. Find the problem and fix it without `!!`.

```kotlin
fun initials(fullName: String?): String {
    val parts = fullName!!.trim().split(" ")
    return parts[0].first().toString() + parts[1].first()
}

fun main() {
    println(initials("Ada Lovelace"))
    println(initials("Plato"))
    println(initials(null))
}
```

What is wrong:

1. `fullName!!` throws `NullPointerException` when the name is `null`.
2. `parts[1]` throws `IndexOutOfBoundsException` for a single-word name such as `"Plato"`.
3. A blank name would make `first()` throw on an empty string.

The fix (solution 4) handles every case with `?:`, `getOrNull` and `firstOrNull`.

## Exercise 5 (real-world scenario): reading optional environment configuration

Services read settings such as `PORT` or `LOG_LEVEL` from environment variables that may be missing or invalid.
Write `portFrom(value: String?)` that returns the port if it is a number between 1 and 65535, otherwise 8080, and
`logLevelFrom(value: String?)` that accepts `DEBUG`, `INFO` or `WARN` in any case and defaults to `INFO`. (In a real
program the values come from `System.getenv("PORT")`; here they are passed in so the output is predictable.)

## Solutions
''',
    "code": [
        {
            "name": "Solution 1: greeting with a default",
            "source": r'''
fun greet(name: String?) {
    val shown = name?.takeIf { it.isNotBlank() } ?: "stranger"
    println("Hello, $shown!")
}

fun main() {
    greet("Mia")
    greet(null)
    greet("   ")
}
''',
            "output": "Hello, Mia!\nHello, stranger!\nHello, stranger!",
            "explain": r'''
- `takeIf { it.isNotBlank() }` returns the value if the condition holds, otherwise `null`.
- So both a `null` name and a blank name reach the Elvis default.
''',
        },
        {
            "name": "Solution 2: total of valid numbers",
            "source": r'''
fun main() {
    val entries: List<String?> = listOf("10", "seven", null, "25", "", "5")
    val numbers = entries.mapNotNull { it?.toIntOrNull() }
    val invalid = entries.filter { it?.toIntOrNull() == null }
    println("Valid count: ${numbers.size}")
    println("Total: ${numbers.sum()}")
    println("Invalid entries: $invalid")
}
''',
            "output": "Valid count: 3\nTotal: 40\nInvalid entries: [seven, null, ]",
            "explain": r'''
- `it?.toIntOrNull()` is `null` both for a `null` entry and for text that is not a number.
- `mapNotNull` keeps 10, 25 and 5 (total 40).
- `filter` keeps the entries whose conversion failed; the empty string prints as nothing between `, ` and `]`.
''',
        },
        {
            "name": "Solution 3: nested optional data",
            "source": r'''
fun setting(
    settings: Map<String, Map<String, String>?>,
    section: String,
    key: String,
    default: String,
): String = settings[section]?.get(key) ?: default

fun main() {
    val settings: Map<String, Map<String, String>?> = mapOf(
        "display" to mapOf("theme" to "dark", "font" to "14"),
        "sound" to null,
    )
    println(setting(settings, "display", "theme", "light"))
    println(setting(settings, "display", "language", "en"))
    println(setting(settings, "network", "proxy", "none"))
    println(setting(settings, "sound", "volume", "50"))
}
''',
            "output": "dark\nen\nnone\n50",
            "explain": r'''
- `settings[section]` is `Map<String, String>?`: null for a missing section *and* for the `"sound"` entry whose
  value is null.
- `?.get(key)` looks up the key only when the section exists; the Elvis operator supplies the default otherwise.
''',
        },
        {
            "name": "Solution 4: initials without crashes",
            "source": r'''
fun initials(fullName: String?): String {
    val parts = fullName?.trim()?.split(" ") ?: return "?"
    val first = parts.getOrNull(0)?.firstOrNull() ?: return "?"
    val last = parts.getOrNull(1)?.firstOrNull()
    return if (last == null) "$first" else "$first$last"
}

fun main() {
    println(initials("Ada Lovelace"))
    println(initials("Plato"))
    println(initials(null))
    println(initials("   "))
}
''',
            "output": "AL\nP\n?\n?",
            "explain": r'''
- A `null` name returns `"?"` immediately through `?: return`.
- `"   ".trim()` is the empty string; splitting it gives a list with one empty string, whose `firstOrNull()` is
  `null`, so the function again returns `"?"`.
- `getOrNull(1)` is `null` for a single word, so only the first initial is returned.
''',
        },
        {
            "name": "Solution 5: optional configuration values",
            "source": r'''
fun portFrom(value: String?): Int =
    value?.trim()?.toIntOrNull()?.takeIf { it in 1..65535 } ?: 8080

fun logLevelFrom(value: String?): String {
    val level = value?.trim()?.uppercase()
    return if (level == "DEBUG" || level == "INFO" || level == "WARN") level else "INFO"
}

fun main() {
    val samples = listOf("9090", " 443 ", "70000", "http", null)
    for (s in samples) {
        println("PORT=$s -> ${portFrom(s)}")
    }
    println(logLevelFrom("debug"))
    println(logLevelFrom("verbose"))
    println(logLevelFrom(null))
}
''',
            "output": "PORT=9090 -> 9090\nPORT= 443  -> 443\nPORT=70000 -> 8080\nPORT=http -> 8080\nPORT=null -> 8080\nDEBUG\nINFO\nINFO",
            "explain": r'''
- Each step of the chain may produce `null`: missing value, not a number, or out of range (`takeIf`).
- `" 443 "` is trimmed before parsing; the printed label still shows the original spaces.
- In `logLevelFrom`, the `if` expression returns `level`, which the compiler smart-casts to `String` because the
  comparisons with non-null strings prove it is not null.
''',
        },
    ],
}

QUIZ = {
    "title": "Quiz: null safety",
    "minutes": 20,
    "body": r'''
## Learning objectives

This quiz checks that you can:

- read nullable types and predict the result of safe calls and Elvis expressions,
- choose the right null-handling tool,
- explain smart casts and the risks of `!!`.
''',
    "quiz": [
        {"type": "mcq", "q": "Which declaration allows the variable to hold `null`?",
         "options": ["val a: String = null", "val a: String? = null", "val a: Null<String> = null", "val a = String(null)"], "answer": 1,
         "explain": "Only a nullable type (`String?`) accepts `null`."},
        {"type": "output", "q": "What does this print?", "code": 'fun main() {\n    val s: String? = null\n    println(s?.length)\n    println(s?.length ?: -1)\n}',
         "answer": "null\n-1", "explain": "The safe call yields `null`; the Elvis operator replaces it with -1."},
        {"type": "truefalse", "q": "`a!!` returns `null` when `a` is null.", "answer": False,
         "explain": "`!!` throws a `NullPointerException` when the value is null."},
        {"type": "multi", "q": "Which of these return a nullable result? (choose all)",
         "options": ['"12".toIntOrNull()', 'listOf(1, 2).first()', 'mapOf("a" to 1)["b"]', 'emptyList<Int>().maxOrNull()'], "answer": [0, 2, 3],
         "explain": "`first()` returns `Int` (and throws on an empty list); the other three return nullable types."},
        {"type": "fill", "q": "Complete so that `n` is 0 when the input is not a number: `val n: Int = text.toIntOrNull() ___ 0`",
         "answer": "?:", "explain": "The Elvis operator supplies the default for a null left side."},
        {"type": "debug", "q": "Why does this not compile, and how do you fix it?",
         "code": "fun shout(text: String?): String {\n    return text.uppercase()\n}",
         "answer": "text is nullable, so a plain call is not allowed; use text?.uppercase() ?: \"\" (or return a String? with text?.uppercase()).",
         "explain": "The compiler only allows safe or asserted calls on nullable receivers."},
        {"type": "mcq", "q": "What does `val x = value as? Int` give when `value` holds the String \"5\"?",
         "options": ["5", "\"5\"", "null", "A ClassCastException"], "answer": 2,
         "explain": "A safe cast that fails returns `null` instead of throwing."},
        {"type": "short", "q": "Why does the compiler not smart-cast a `var` property of a class after `if (obj.prop != null)`?",
         "answer": "Another piece of code (or thread) could change the property between the check and the use, so the check does not guarantee it is still non-null; copy it to a local val first.",
         "explain": "Smart casts require the compiler to prove the value cannot change after the check."},
        {"type": "output", "q": "What does this print?", "code": 'fun main() {\n    val names = listOf("Ann", null, "Bo")\n    println(names.filterNotNull().size)\n    println(names[1]?.length ?: "none")\n}',
         "answer": "2\nnone", "explain": "Two non-null names remain; element 1 is null, so the Elvis default \"none\" is printed."},
    ],
}

ASSIGNMENT = {
    "title": "Assignment: safe user-profile parser",
    "minutes": 75,
    "body": r'''
## Learning objectives

This assignment checks that you can:

- process untrusted records in which any field may be missing or invalid,
- use safe calls, `?:`, `takeIf`, `getOrNull` and `toIntOrNull` instead of `!!`,
- produce a clean report with sensible defaults.
''',
    "assignment": {
        "title": "Safe user-profile parser",
        "brief": r'''
A sign-up form exports records as `name;age;email` strings, but the export is unreliable: some records are `null`,
fields can be empty or missing, ages may not be numbers and emails may be malformed. Write a program that parses a
list of such records without ever crashing, prints one line per record and finishes with a short summary.
''',
        "requirements": [
            "Store the records in a `List<String?>`: `\"Asha;29;asha@example.com\"`, `\"Ben;;ben@example.com\"`, `\";41;\"`, `null`, `\"Kiran;abc;kiran@example\"`.",
            "Write `parseName(field: String?): String` returning the trimmed name or `\"Unknown\"` if missing or blank.",
            "Write `parseAge(field: String?): Int?` returning an age between 0 and 120 or `null`.",
            "Write `parseEmail(field: String?): String?` that accepts an address only if it contains `@` and the part after `@` contains a dot.",
            "For a `null` record print `Record N: empty record skipped`; otherwise print `Record N: <name> | age <age or 'not given'> | email <email or 'invalid or missing'>`.",
            "Finish with the number of valid ages and their average (`average()` returns a `Double`).",
            "Do not use `!!` anywhere.",
        ],
        "rubric": [
            ("Program compiles and processes every record without crashing", 15),
            ("parseName handles missing and blank values", 10),
            ("parseAge rejects non-numbers and out-of-range values", 15),
            ("parseEmail validation as specified", 15),
            ("Correct per-record output, including null records", 20),
            ("Summary with count and average of valid ages", 10),
            ("No !!; idiomatic use of ?., ?:, takeIf, getOrNull", 15),
        ],
        "hints": [
            "`\"Ben;;x\".split(\";\")` gives `[Ben, , x]`: an empty middle field, not a missing one.",
            "`parts.getOrNull(2)` is `null` if the record has fewer than three fields.",
            "`text.substringAfter(\"@\")` returns the part after the first `@`.",
            "`for ((index, record) in records.withIndex())` gives a 0-based index with each element.",
        ],
        "solution": {
            "name": "Safe user-profile parser",
            "source": r'''
fun parseName(field: String?): String = field?.trim()?.takeIf { it.isNotEmpty() } ?: "Unknown"

fun parseAge(field: String?): Int? = field?.trim()?.toIntOrNull()?.takeIf { it in 0..120 }

fun parseEmail(field: String?): String? =
    field?.trim()?.takeIf { "@" in it && "." in it.substringAfter("@") }

fun main() {
    val records: List<String?> = listOf(
        "Asha;29;asha@example.com",
        "Ben;;ben@example.com",
        ";41;",
        null,
        "Kiran;abc;kiran@example",
    )
    val ages = mutableListOf<Int>()

    for ((index, record) in records.withIndex()) {
        val number = index + 1
        if (record == null) {
            println("Record $number: empty record skipped")
            continue
        }
        val parts = record.split(";")
        val name = parseName(parts.getOrNull(0))
        val age = parseAge(parts.getOrNull(1))
        val email = parseEmail(parts.getOrNull(2))
        age?.let { ages.add(it) }
        println("Record $number: $name | age ${age ?: "not given"} | email ${email ?: "invalid or missing"}")
    }

    println("Valid ages: ${ages.size}")
    println("Average age: ${ages.average()}")
}
''',
            "output": "Record 1: Asha | age 29 | email asha@example.com\nRecord 2: Ben | age not given | email ben@example.com\nRecord 3: Unknown | age 41 | email invalid or missing\nRecord 4: empty record skipped\nRecord 5: Kiran | age not given | email invalid or missing\nValid ages: 2\nAverage age: 35.0",
            "explain": r'''
- Record 2 has an empty age field: `"".toIntOrNull()` is `null`, so the age is "not given".
- Record 3 has an empty name (`"Unknown"`) and an empty email (no `@`).
- Record 4 is `null`; after the `if (record == null) ... continue`, `record` is smart-cast to `String` below.
- In record 5 the age `"abc"` is not a number and `kiran@example` has no dot after the `@`.
- The valid ages are 29 and 41; `average()` returns the `Double` 35.0.
- `continue` skips to the next loop iteration (module 4).
''',
        },
    },
}

MODULE = {
    "title": "Null Safety",
    "description": "Nullable and non-null types, safe calls, the Elvis operator, not-null assertions, smart casts and safe casts.",
    "sections": [
        {"title": "Concepts", "description": "Nullable types, safe calls, Elvis, !! and smart casts.", "lessons": [L_NULLABLE, L_ELVIS]},
        {"title": "Practice", "description": "Graded exercises with solutions.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and programming assignment.", "lessons": [QUIZ, ASSIGNMENT]},
    ],
}
