"""Module 2: Variables, Data Types and Operators."""

L_VARS = {
    "title": "Variables with val and var",
    "minutes": 40,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare read-only variables with `val` and mutable variables with `var`,
- explain type inference and write explicit type annotations,
- choose between `val`, `var` and `const val`,
- follow Kotlin's naming conventions for variables and constants.

## What a variable is

A **variable** is a name bound to a value stored in memory. Kotlin has two keywords for declaring one:

| Keyword | Meaning | Can be reassigned? |
|---|---|---|
| `val` | *value*: a read-only reference | no |
| `var` | *variable*: a mutable reference | yes |

```kotlin
val pi = 3.14159       // read-only
var counter = 0        // mutable
counter = counter + 1  // allowed
// pi = 3.0            // compile-time error: Val cannot be reassigned
```

The rule of thumb used by professional Kotlin developers is simple: **declare everything with `val`, and change to
`var` only when the value really must change.** Read-only variables make programs easier to reason about: once you
have read the line where a `val` is declared, you know its value for the rest of the scope.

## Type inference and explicit types

Kotlin is **statically typed**: every variable has a type that is fixed when the program is compiled. You rarely
have to write it, because the compiler **infers** it from the initial value:

```kotlin
val city = "Lisbon"    // String
val year = 2025        // Int
val ratio = 0.75       // Double
val ready = false      // Boolean
```

You can always write the type explicitly after a colon:

```kotlin
val city: String = "Lisbon"
var temperature: Double = 21.5
```

Explicit types are useful when:

- you declare a variable without initialising it immediately,
- the inferred type is not the one you want (for example you want a `Long` but the literal looks like an `Int`),
- the declaration is part of a public API and you want the type documented.

Because the type is fixed, assigning a value of another type is an error:

```kotlin
var count = 10
count = "ten"   // error: type mismatch, inferred type is String but Int was expected
```

## Declaring now, assigning later

A `val` may be declared without a value as long as the compiler can prove it is assigned **exactly once** before it
is read. The type must then be written explicitly:

```kotlin
val grade: String
if (score >= 50) {
    grade = "pass"
} else {
    grade = "fail"
}
```

In module 4 you will see a shorter way to write this, because `if` is an expression in Kotlin.

## Compound assignment

Mutable variables support shorthand operators:

| Shorthand | Same as |
|---|---|
| `x += 5` | `x = x + 5` |
| `x -= 2` | `x = x - 2` |
| `x *= 3` | `x = x * 3` |
| `x /= 4` | `x = x / 4` |
| `x %= 7` | `x = x % 7` |
| `x++` / `x--` | add or subtract 1 |

## Read-only is not the same as immutable

`val` makes the **reference** read-only: the variable always points to the same object. If that object itself is
mutable, its contents can still change:

```kotlin
val scores = mutableListOf(70, 85)
scores.add(92)                 // allowed: the list changes, the variable does not
// scores = mutableListOf()    // error: Val cannot be reassigned
```

Module 7 explains read-only and mutable collections in detail.

## Compile-time constants: const val

A `const val` is a value known while compiling. It must be declared at the top level of a file (or inside an
`object`), must be a primitive type or `String`, and must be initialised with a constant expression:

```kotlin
const val MAX_USERS = 100
const val APP_NAME = "Tracker"
```

The compiler substitutes the value everywhere it is used. Use `const val` for fixed configuration values such as
limits and names; use ordinary `val` for values computed while the program runs.

## Naming conventions

| Kind | Convention | Example |
|---|---|---|
| local variables, properties, functions | lowerCamelCase | `totalPrice`, `isActive` |
| constants (`const val`, top-level immutable values) | SCREAMING_SNAKE_CASE | `MAX_RETRIES` |
| classes and types | UpperCamelCase | `ShoppingCart` |

Names may contain letters, digits and underscores and must not start with a digit. Kotlin keywords such as `val`,
`fun` or `when` cannot be used as names. Choose descriptive names: `elapsedSeconds` says much more than `t`.

## Scope

A variable exists from its declaration to the end of the block `{ ... }` in which it is declared. Two variables in
different blocks may share a name, but avoid **shadowing** (declaring an inner variable with the same name as an
outer one): the compiler warns about it because it is a common source of confusion.
''',
    "code": [
        {
            "name": "val and var in action",
            "source": r'''
fun main() {
    val course = "Kotlin Programming"
    var lessonsDone = 0
    println("Course: $course")
    println("Lessons done: $lessonsDone")

    lessonsDone = lessonsDone + 1
    lessonsDone += 2
    println("Lessons done: $lessonsDone")

    val total: Int = 90
    val remaining = total - lessonsDone
    println("Remaining: $remaining of $total")
}
''',
            "output": "Course: Kotlin Programming\nLessons done: 0\nLessons done: 3\nRemaining: 87 of 90",
            "explain": r'''
- `course` never changes, so it is a `val`; `lessonsDone` changes, so it is a `var`.
- `lessonsDone = lessonsDone + 1` and `lessonsDone += 2` both reassign the variable; the value becomes 3.
- `val total: Int = 90` shows an explicit type annotation; `remaining` is inferred as `Int`.
''',
        },
        {
            "name": "Deferred assignment and a read-only reference to a mutable list",
            "source": r'''
fun main() {
    val scores = mutableListOf(70, 85)
    scores.add(92)
    println("Scores: $scores")

    val best = scores.max()
    val grade: String
    if (best >= 90) {
        grade = "A"
    } else {
        grade = "B"
    }
    println("Best: $best, grade: $grade")

    var counter = 10
    counter -= 3
    counter *= 2
    println("Counter: $counter")
}
''',
            "output": "Scores: [70, 85, 92]\nBest: 92, grade: A\nCounter: 14",
            "explain": r'''
- `scores` is a `val`, yet `scores.add(92)` works: the list object is mutable, only the reference is fixed.
- Printing a list shows its elements in square brackets separated by commas.
- `scores.max()` returns the largest element, 92.
- `grade` is declared without a value; the compiler accepts it because each branch of the `if` assigns it once.
- `counter` goes 10, then 7 (`-= 3`), then 14 (`*= 2`).
''',
        },
        {
            "name": "Type inference and const val",
            "source": r'''
const val MAX_USERS = 100

fun main() {
    val count = 42
    val price = 19.99
    val ratio = 0.5f
    val big = 3_000_000_000
    val initial = 'K'
    val active = true
    val title = "Kotlin"

    println("count: ${count::class.simpleName}")
    println("price: ${price::class.simpleName}")
    println("ratio: ${ratio::class.simpleName}")
    println("big: ${big::class.simpleName}")
    println("initial: ${initial::class.simpleName}")
    println("active: ${active::class.simpleName}")
    println("title: ${title::class.simpleName}")
    println("Max users: $MAX_USERS")
}
''',
            "output": "count: Int\nprice: Double\nratio: Float\nbig: Long\ninitial: Char\nactive: Boolean\ntitle: String\nMax users: 100",
            "explain": r'''
- `x::class.simpleName` asks for the name of the value's type, which shows what the compiler inferred.
- A whole number that fits in 32 bits is an `Int`; `3_000_000_000` is too large for `Int`, so it becomes `Long`.
  Underscores in number literals only improve readability.
- A decimal literal is a `Double`; the `f` suffix makes it a `Float`.
- `'K'` (single quotes) is a `Char`; `"Kotlin"` (double quotes) is a `String`.
- `MAX_USERS` is a compile-time constant declared at the top level of the file.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Using `var` everywhere.** It compiles, but you lose the guarantee that values do not change unexpectedly. The
  IDE suggests "Variable is never modified and can be declared immutable using 'val'"; accept it.
- **Assuming `val` makes an object immutable.** A `val` holding a `MutableList` can still have elements added.
- **Declaring a variable without a type and without a value** (`val x`): the compiler cannot infer anything.
- **Assigning a different type later**: a variable inferred as `Int` can never hold a `String` or even a `Double`.
- **Using `const val` inside a function**: `const` is only allowed at the top level or inside objects.

## Key points

- `val` = read-only reference, `var` = reassignable; prefer `val`.
- Types are inferred from the initial value and fixed at compile time.
- `const val` declares compile-time constants of primitive types or `String`.
- Use lowerCamelCase for variables and SCREAMING_SNAKE_CASE for constants.
''',
    "links": [
        ("https://kotlinlang.org/docs/basic-syntax.html", "Basic syntax: variables (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/coding-conventions.html", "Kotlin coding conventions (kotlinlang.org)"),
        ("https://www.youtube.com/watch?v=F9UC9DY-vIU", "Video: Kotlin Course - Tutorial for Beginners (freeCodeCamp.org)"),
    ],
}

L_TYPES = {
    "title": "Basic types: numbers, characters, booleans and strings",
    "minutes": 50,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- choose an appropriate number type and explain its range,
- explain integer overflow and floating-point rounding,
- work with `Char` and `Boolean` values,
- use the most common `String` operations, escape sequences and raw strings.

## Everything is an object

In Kotlin every value is an object with properties and functions: you can write `42.toString()` or `'a'.isLetter()`.
On the JVM the compiler still stores numbers, characters and booleans as fast primitive values whenever possible, so
this convenience costs nothing.

## Integer types

| Type | Size | Range | Literal example |
|---|---|---|---|
| `Byte` | 8 bits | -128 to 127 | `val b: Byte = 10` |
| `Short` | 16 bits | -32 768 to 32 767 | `val s: Short = 300` |
| `Int` | 32 bits | about -2.1 to 2.1 billion | `42` |
| `Long` | 64 bits | about +/- 9.2 * 10^18 | `42L`, `3_000_000_000` |

`Int` is the default for whole numbers; use `Long` for values that may exceed about two billion (file sizes,
milliseconds since 1970, money in the smallest unit for large sums). Literals can be written in hexadecimal
(`0xFF`) and binary (`0b1010`), and underscores group digits (`1_000_000`).

Kotlin also has **unsigned** types (`UByte`, `UShort`, `UInt`, `ULong`, literal suffix `u`), mainly for low-level
work such as bytes from a network protocol.

### Overflow

Integer arithmetic does not check for overflow. When a result is too large for the type it **wraps around**:
`Int.MAX_VALUE + 1` becomes `Int.MIN_VALUE`. No error is reported. Convert to `Long` *before* the calculation
when the result may be large.

## Floating-point types

| Type | Size | Precision | Literal example |
|---|---|---|---|
| `Float` | 32 bits | about 6-7 decimal digits | `2.5f` |
| `Double` | 64 bits | about 15-16 decimal digits | `2.5`, `1e6` |

`Double` is the default. Floating-point numbers are stored in binary, so most decimal fractions (0.1, 0.2) are
**approximations**. That is why `0.1 + 0.2` prints `0.30000000000000004`. For display, format the number
(`"%.2f".format(x)`); for money, store whole numbers of the smallest unit (cents, paise) or use
`java.math.BigDecimal`.

Kotlin never converts between number types silently: a `Double` cannot be assigned to an `Int` variable without an
explicit conversion (next lesson). Arithmetic between different types promotes to the wider one: `Int + Double`
gives a `Double`.

## Characters

A `Char` holds one 16-bit Unicode character, written in single quotes: `'A'`, `'7'`, `'\n'`. Useful functions:

| Expression | Result |
|---|---|
| `'k'.uppercaseChar()` | `'K'` |
| `'k'.code` | `107` (the Unicode code) |
| `'7'.isDigit()` | `true` |
| `'7'.digitToInt()` | `7` |
| `'x'.isLetter()` | `true` |
| `' '.isWhitespace()` | `true` |

A `Char` is not a number: `'7' + 1` is the character `'8'`, but `'7'.digitToInt()` is needed to get the number 7.

## Booleans

`Boolean` has two values, `true` and `false`. The logical operators are `&&` (and), `||` (or) and `!` (not).
`&&` and `||` are **short-circuit**: the right side is evaluated only if it can change the result.

## Strings

A `String` is an immutable sequence of characters. Every operation that seems to change a string actually returns
a new one.

| Operation | Example | Result |
|---|---|---|
| length | `"Kotlin".length` | `6` |
| character at index | `"Kotlin"[0]` | `'K'` |
| last character | `"Kotlin".last()` | `'n'` |
| upper/lower case | `"Kotlin".uppercase()` | `"KOTLIN"` |
| part of a string | `"Kotlin".substring(1, 4)` | `"otl"` (end index excluded) |
| search | `"Kotlin".contains("lin")` | `true` |
| remove surrounding spaces | `"  hi  ".trim()` | `"hi"` |
| repeat | `"ab".repeat(3)` | `"ababab"` |
| split | `"a,b,c".split(",")` | `[a, b, c]` |

Strings are compared by content with `==` (unlike Java, where `==` compares references). Use
`equals(other, ignoreCase = true)` to ignore case, and `<`/`>` for alphabetical (Unicode) order.

### Escape sequences

| Escape | Meaning |
|---|---|
| `\n` | new line |
| `\t` | tab |
| `\\` | backslash |
| `\"` | double quote |
| `\$` | dollar sign |
| `\u00E9` | a Unicode character (`é`) |

### Raw strings

A string between triple quotes `"""..."""` is **raw**: backslashes are not escapes and the text may span several
lines. `trimMargin()` removes the indentation up to a `|` marker, and `trimIndent()` removes the common indentation.
Raw strings are ideal for multi-line text, regular expressions and Windows paths. Templates (`$name`) still work in
raw strings.
''',
    "code": [
        {
            "name": "Number ranges, overflow and floating-point precision",
            "source": r'''
fun main() {
    println("Int range: ${Int.MIN_VALUE} to ${Int.MAX_VALUE}")
    println("Long max: ${Long.MAX_VALUE}")
    println("Byte range: ${Byte.MIN_VALUE} to ${Byte.MAX_VALUE}")

    val max = Int.MAX_VALUE
    println("Int overflow: ${max + 1}")
    println("Long instead: ${max.toLong() + 1}")

    println("0.1 + 0.2 = ${0.1 + 0.2}")
    println("Float: ${1.0f / 3}")
    println("Double: ${1.0 / 3}")
    println("Rounded: ${"%.2f".format(0.1 + 0.2)}")
}
''',
            "output": "Int range: -2147483648 to 2147483647\nLong max: 9223372036854775807\nByte range: -128 to 127\nInt overflow: -2147483648\nLong instead: 2147483648\n0.1 + 0.2 = 0.30000000000000004\nFloat: 0.33333334\nDouble: 0.3333333333333333\nRounded: 0.30",
            "explain": r'''
- `MIN_VALUE`/`MAX_VALUE` are constants on each number type.
- `max + 1` wraps around to the smallest `Int` without any error.
- `max.toLong() + 1` converts first, so the addition is done in 64 bits and gives the correct value.
- `0.1 + 0.2` shows the binary rounding error of `Double`.
- A `Float` keeps about 7 significant digits, a `Double` about 16.
- `"%.2f".format(...)` rounds to two decimals for display only; the stored value is unchanged.
''',
        },
        {
            "name": "Characters, booleans and string functions",
            "source": r'''
fun main() {
    val letter = 'k'
    println(letter.uppercaseChar())
    println(letter.code)
    println('7'.isDigit())
    println('7'.digitToInt() + 1)

    val isWeekend = true
    val isHoliday = false
    println("Day off: ${isWeekend || isHoliday}")
    println("Both: ${isWeekend && isHoliday}")
    println("Not weekend: ${!isWeekend}")

    val word = "Kotlin"
    println(word.length)
    println(word[0])
    println(word.last())
    println(word.uppercase())
    println(word.substring(1, 4))
    println(word.contains("lin"))
    println(word.reversed())
    println("  padded  ".trim() + "|")
}
''',
            "output": "K\n107\ntrue\n8\nDay off: true\nBoth: false\nNot weekend: false\n6\nK\nn\nKOTLIN\notl\ntrue\nniltoK\npadded|",
            "explain": r'''
- `uppercaseChar()` returns a new `Char`; `code` is the Unicode number of `'k'` (107).
- `digitToInt()` turns the character `'7'` into the number 7, so adding 1 gives 8.
- `||` is true if either side is true; `&&` only if both are; `!` negates.
- Indexing starts at 0, so `word[0]` is `K`; `substring(1, 4)` takes indices 1, 2 and 3.
- `reversed()` and `trim()` return new strings; `word` itself never changes.
''',
        },
        {
            "name": "Raw strings, escapes and string comparison",
            "source": r'''
fun main() {
    val menu = """
        |1. Start
        |2. Settings
        |3. Quit
    """.trimMargin()
    println(menu)

    val a = "kotlin"
    val b = "KOTLIN".lowercase()
    println(a == b)
    println(a.equals("Kotlin", ignoreCase = true))
    println("apple" < "banana")

    val path = "C:\\Users\\dev"
    val rawPath = """C:\Users\dev"""
    println(path)
    println(path == rawPath)
    println("Price: \$5 and a \"quote\"")
}
''',
            "output": "1. Start\n2. Settings\n3. Quit\ntrue\ntrue\ntrue\nC:\\Users\\dev\ntrue\nPrice: $5 and a \"quote\"",
            "explain": r'''
- The raw string spans several lines; `trimMargin()` drops everything up to and including each `|` and removes
  the empty first and last lines.
- `==` compares string **contents**, so `"kotlin"` equals the lower-cased `"KOTLIN"`.
- `equals(..., ignoreCase = true)` ignores letter case; `<` compares alphabetically.
- In a normal string `\\` is one backslash; in a raw string the backslash is literal, so both paths are equal.
- `\$` prints a dollar sign and `\"` a double quote inside a normal string.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Comparing doubles with `==`** after calculations: `0.1 + 0.2 == 0.3` is `false`. Compare with a tolerance,
  for example `abs(a - b) < 1e-9` (`import kotlin.math.abs`).
- **Ignoring overflow**: multiplying two large `Int`s silently produces a wrong (often negative) number.
- **Using `'7' + 1` expecting 8**: on a `Char` it gives the next character `'8'`; use `digitToInt()`.
- **Off-by-one in `substring`**: the end index is excluded.
- **Expecting `trim()` or `uppercase()` to change the original string**: strings are immutable; use the returned
  value.

## Key points

- `Int` and `Double` are the default number types; `Long` for big whole numbers, `Float` with the `f` suffix.
- Integer overflow wraps around silently; floating-point values are binary approximations.
- `Char` uses single quotes, `String` double quotes; strings are immutable and compared by content with `==`.
- Raw strings (`"""..."""`) keep backslashes and line breaks literally.
''',
    "links": [
        ("https://kotlinlang.org/docs/basic-types.html", "Basic types (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/numbers.html", "Numbers (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/characters.html", "Characters (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/booleans.html", "Booleans (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/strings.html", "Strings (kotlinlang.org)"),
    ],
}

L_OPS = {
    "title": "Operators and type conversion",
    "minutes": 45,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, comparison, logical and range operators,
- predict the result of integer division and the remainder operator,
- explain operator precedence and the difference between `==` and `===`,
- convert between number types and between numbers and strings.

## Arithmetic operators

| Operator | Meaning | `17` and `5` |
|---|---|---|
| `+` | addition | `22` |
| `-` | subtraction | `12` |
| `*` | multiplication | `85` |
| `/` | division | `3` (both `Int`: whole-number division) |
| `%` | remainder | `2` |

When both operands are integers, `/` performs **integer division**: the fractional part is discarded (truncated
towards zero). To get `3.4`, at least one operand must be a floating-point number: `17.0 / 5` or
`a.toDouble() / b`.

The remainder `%` takes the sign of the left operand: `-17 % 5` is `-2`. If you need a result that is always
between 0 and the divisor (for example for clock arithmetic), use `mod`: `(-17).mod(5)` is `3`.

### Increment and decrement

`x++` and `x--` change a `var` by one. In an expression, the **postfix** form (`x++`) yields the old value and the
**prefix** form (`++x`) yields the new value. Using them inside larger expressions makes code hard to read, so most
developers use them only as standalone statements.

## Precedence

From highest to lowest (the most important levels):

| Level | Operators |
|---|---|
| postfix | `x++`, `x--`, `.`, `?.` |
| prefix | `-x`, `!x`, `++x` |
| multiplicative | `*`, `/`, `%` |
| additive | `+`, `-` |
| range | `..`, `..<` |
| comparison | `<`, `>`, `<=`, `>=` |
| equality | `==`, `!=` |
| logical and | `&&` |
| logical or | `\|\|` |
| assignment | `=`, `+=`, ... |

So `2 + 3 * 4` is `14`. Use parentheses whenever the order is not obvious to a reader; they cost nothing.

## Comparison and logical operators

`<`, `>`, `<=`, `>=`, `==` and `!=` produce a `Boolean`. Combine conditions with `&&`, `||` and `!`. The `in`
operator checks membership in a range or collection: `age in 13..19` is true for teenagers, and `!in` is its
negation.

## Equality: == and ===

- `==` is **structural equality**: are the two values equal in content? It calls `equals()` and handles `null`.
- `===` is **referential equality**: are both references the *same object* in memory?

For strings and data you almost always want `==`. `===` is rarely needed.

## Bitwise operations

Kotlin has no special symbols for bit operations; they are named infix functions on `Int` and `Long`: `and`, `or`,
`xor`, `inv()`, `shl` (shift left), `shr` (shift right) and `ushr` (unsigned shift right). Example:
`0b1100 and 0b1010` is `0b1000` (8). You will need them mainly for flags and low-level formats.

## Explicit type conversion

Kotlin never widens numbers implicitly in assignments. A value of one type must be converted with a function:

| Function | Example | Result |
|---|---|---|
| `toInt()` | `9.99.toInt()` | `9` (truncates) |
| `toLong()` | `42.toLong()` | `42L` |
| `toDouble()` | `7.toDouble()` | `7.0` |
| `roundToInt()` | `9.99.roundToInt()` | `10` (needs `import kotlin.math.roundToInt`) |
| `toString()` | `42.toString()` | `"42"` |
| `String.toInt()` | `"42".toInt()` | `42` (throws on invalid text) |
| `String.toIntOrNull()` | `"abc".toIntOrNull()` | `null` (module 3) |
| `Char(code)` | `Char(65)` | `'A'` |
| `Char.code` | `'A'.code` | `65` |

Converting to a smaller type keeps only the low bits: `300.toByte()` is `44` (300 - 256). Converting a `Double`
to `Int` truncates towards zero; `roundToInt()` rounds to the nearest whole number with halves rounded up
(towards positive infinity), so `2.5` becomes `3` and `-2.5` becomes `-2`.

In arithmetic, mixed types are fine: `Int * Long` gives `Long`, `Int + Double` gives `Double`. The conversion
rule only applies when *assigning* or *passing* a value.
''',
    "code": [
        {
            "name": "Arithmetic, integer division and increment",
            "source": r'''
fun main() {
    val a = 17
    val b = 5
    println("a + b = ${a + b}")
    println("a - b = ${a - b}")
    println("a * b = ${a * b}")
    println("a / b = ${a / b}")
    println("a % b = ${a % b}")
    println("a / b as Double = ${a.toDouble() / b}")
    println("-17 / 5 = ${-17 / 5}")
    println("-17 % 5 = ${-17 % 5}")
    println("(-17).mod(5) = ${(-17).mod(5)}")

    var x = 5
    println("x++ gives ${x++}, now x = $x")
    println("++x gives ${++x}, now x = $x")

    println("2 + 3 * 4 = ${2 + 3 * 4}")
    println("(2 + 3) * 4 = ${(2 + 3) * 4}")
}
''',
            "output": "a + b = 22\na - b = 12\na * b = 85\na / b = 3\na % b = 2\na / b as Double = 3.4\n-17 / 5 = -3\n-17 % 5 = -2\n(-17).mod(5) = 3\nx++ gives 5, now x = 6\n++x gives 7, now x = 7\n2 + 3 * 4 = 14\n(2 + 3) * 4 = 20",
            "explain": r'''
- `17 / 5` with two `Int`s is 3: the fraction is discarded. Converting `a` to `Double` gives 3.4.
- Integer division truncates towards zero, so `-17 / 5` is -3, and `-17 % 5` keeps the sign of the left operand.
- `mod` always returns a non-negative result for a positive divisor.
- A template is evaluated left to right: `${x++}` yields 5 and then `x` becomes 6; `${++x}` makes `x` 7 first.
- Multiplication binds tighter than addition unless parentheses say otherwise.
''',
        },
        {
            "name": "Comparison, logical operators, ranges and equality",
            "source": r'''
fun main() {
    val age = 20
    val hasTicket = true
    println(age >= 18)
    println(age >= 18 && hasTicket)
    println(age < 13 || age > 65)
    println(age in 13..19)
    println(age !in 13..19)

    val s1 = "hello"
    val s2 = String(charArrayOf('h', 'e', 'l', 'l', 'o'))
    println(s1 == s2)
    println(s1 === s2)

    println(0b1100 and 0b1010)
    println(1 shl 4)
}
''',
            "output": "true\ntrue\nfalse\nfalse\ntrue\ntrue\nfalse\n8\n16",
            "explain": r'''
- `age >= 18 && hasTicket`: both are true, so the result is true.
- `age < 13 || age > 65`: neither side is true.
- `13..19` is a range; 20 is not in it, so `in` is false and `!in` is true.
- `s2` is built from characters at run time, so it is a different object with the same content:
  `==` (content) is true, `===` (same object) is false.
- `and` combines bits: 1100 and 1010 is 1000 (8). `shl 4` shifts 1 left by four bits (16).
''',
        },
        {
            "name": "Converting between types",
            "source": r'''
import kotlin.math.roundToInt

fun main() {
    val n = "42".toInt()
    println(n + 8)
    val price = "19.99".toDouble()
    println("%.2f".format(price * 2))

    val d = 9.99
    println(d.toInt())
    println(d.roundToInt())
    println(2.5.roundToInt())
    println((-2.5).roundToInt())

    println(Char(65))
    println('A'.code)

    val big: Long = n.toLong() * 1_000_000_000
    println(big)
    println(n.toString() + "!")
    println(300.toByte())
}
''',
            "output": "50\n39.98\n9\n10\n3\n-2\nA\n65\n42000000000\n42!\n44",
            "explain": r'''
- `"42".toInt()` parses text into a number; `"19.99".toDouble()` parses a decimal.
- `toInt()` on a `Double` truncates (9), while `roundToInt()` rounds to the nearest whole number (10).
  Halves round up: 2.5 becomes 3 and -2.5 becomes -2.
- `Char(65)` creates the character with code 65 (`A`); `.code` goes the other way.
- `n.toLong() * 1_000_000_000` multiplies in 64 bits; with `Int`s it would overflow.
- `toString()` turns a number into text so `+` concatenates instead of adding.
- `300.toByte()` keeps only the lowest 8 bits: 300 - 256 = 44.
''',
        },
    ],
    "after": r'''
## Common mistakes

- **Expecting `7 / 2` to be `3.5`.** Both operands are `Int`, so it is 3. Write `7 / 2.0` or `7.toDouble() / 2`.
- **Converting after an overflow**: `(a * b).toLong()` is too late if `a * b` already overflowed; write
  `a.toLong() * b`.
- **Using `===` to compare strings or numbers.** Use `==`.
- **Assigning an `Int` to a `Long` or `Double` variable** without conversion: `val d: Double = 5` does not compile;
  write `5.0` or `5.toDouble()`.
- **`"12" + 3`** gives the string `"123"`, not 15: `+` with a string on the left concatenates.

## Key points

- Integer `/` truncates; `%` keeps the sign of the left operand; `mod` is always non-negative.
- `==` compares content, `===` compares identity.
- Conversions are explicit: `toInt()`, `toLong()`, `toDouble()`, `toString()`, `roundToInt()`.
- Parentheses make precedence explicit and code easier to read.
''',
    "links": [
        ("https://kotlinlang.org/docs/numbers.html", "Numbers: operations and conversions (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/equality.html", "Equality (kotlinlang.org)"),
        ("https://kotlinlang.org/docs/keyword-reference.html", "Keywords and operators (kotlinlang.org)"),
    ],
}

L_PRACTICE = {
    "title": "Practice: variables, types and operators",
    "minutes": 50,
    "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- combine variables, integer division and remainder to break quantities into units,
- format floating-point results for display,
- recognise overflow and integer-division bugs and fix them.

## Exercise 1 (beginner): seconds to hours, minutes and seconds

Store a number of seconds (7384) and print it as hours, minutes and seconds:
`7384 seconds = 2 h 3 min 4 s`. Use only `/` and `%`.

## Exercise 2 (beginner): average of three marks

Store three marks (78, 85, 91). Print the integer average and the exact average with two decimals. Explain why the
two values differ.

## Exercise 3 (intermediate): digits of a number

For a four-digit number (4721) print each digit, the sum of the digits and the number reversed (1274). Compute the
digits with `/` and `%`, and produce the reversed number with string functions as a check.

## Exercise 4 (debugging): the population report

This program compiles but prints wrong values. Find both bugs.

```kotlin
fun main() {
    val population = 3_500_000
    val growthPerMille = 12
    val inThousandYears = population * 1000
    val growthRate = growthPerMille / 1000
    println("Population x 1000: $inThousandYears")
    println("Growth rate: $growthRate")
}
```

What is wrong:

1. `population * 1000` is 3 500 000 000, larger than `Int.MAX_VALUE`, so it overflows and prints a negative
   number (`-794967296`). Fix: `population.toLong() * 1000`.
2. `growthPerMille / 1000` is integer division: 12 / 1000 is 0. Fix: `growthPerMille / 1000.0`, which gives
   `0.012`.

## Exercise 5 (advanced, real-world scenario): fuel cost of a trip

A delivery company estimates the fuel cost of each trip. Given the distance (350 km), the vehicle's consumption
(6.5 litres per 100 km) and the fuel price (102.75 per litre), print the litres needed and the cost, both with two
decimals, and the cost per kilometre, also with two decimals.

## Solutions
''',
    "code": [
        {
            "name": "Solution 1: seconds to h, min, s",
            "source": r'''
fun main() {
    val totalSeconds = 7384
    val hours = totalSeconds / 3600
    val minutes = totalSeconds % 3600 / 60
    val seconds = totalSeconds % 60
    println("$totalSeconds seconds = $hours h $minutes min $seconds s")
}
''',
            "output": "7384 seconds = 2 h 3 min 4 s",
            "explain": r'''
- 7384 / 3600 = 2 whole hours.
- `%` and `/` have the same precedence and run left to right: 7384 % 3600 = 184, then 184 / 60 = 3.
- 7384 % 60 = 4 seconds remain.
''',
        },
        {
            "name": "Solution 2: average of three marks",
            "source": r'''
fun main() {
    val m1 = 78
    val m2 = 85
    val m3 = 91
    val sum = m1 + m2 + m3
    println("Sum: $sum")
    println("Integer average: ${sum / 3}")
    println("Exact average: ${"%.2f".format(sum / 3.0)}")
}
''',
            "output": "Sum: 254\nInteger average: 84\nExact average: 84.67",
            "explain": r'''
- 254 / 3 with integers discards the remainder: 84.
- Dividing by `3.0` gives 84.666..., which `%.2f` rounds to 84.67.
''',
        },
        {
            "name": "Solution 3: digits of a number",
            "source": r'''
fun main() {
    val n = 4721
    val thousands = n / 1000
    val hundreds = n / 100 % 10
    val tens = n / 10 % 10
    val units = n % 10
    println("Digits: $thousands $hundreds $tens $units")
    println("Sum of digits: ${thousands + hundreds + tens + units}")

    val reversed = units * 1000 + tens * 100 + hundreds * 10 + thousands
    println("Reversed: $reversed")
    println("Check: ${n.toString().reversed().toInt() == reversed}")
}
''',
            "output": "Digits: 4 7 2 1\nSum of digits: 14\nReversed: 1274\nCheck: true",
            "explain": r'''
- Dividing by a power of ten drops digits on the right; `% 10` keeps the last digit.
- 4721 / 100 = 47, and 47 % 10 = 7.
- The reversed number is rebuilt with place values; converting to text, reversing and parsing confirms it.
''',
        },
        {
            "name": "Solution 4: the population report, fixed",
            "source": r'''
fun main() {
    val population = 3_500_000
    val growthPerMille = 12
    val inThousandYears = population.toLong() * 1000
    val growthRate = growthPerMille / 1000.0
    println("Population x 1000: $inThousandYears")
    println("Growth rate: $growthRate")
}
''',
            "output": "Population x 1000: 3500000000\nGrowth rate: 0.012",
            "explain": "Converting to `Long` before multiplying avoids the overflow; dividing by `1000.0` keeps the fraction.",
        },
        {
            "name": "Solution 5: fuel cost of a trip",
            "source": r'''
fun main() {
    val distanceKm = 350
    val litresPer100Km = 6.5
    val pricePerLitre = 102.75

    val litres = distanceKm * litresPer100Km / 100
    val cost = litres * pricePerLitre
    val costPerKm = cost / distanceKm

    println("Distance: $distanceKm km")
    println("Fuel needed: ${"%.2f".format(litres)} L")
    println("Fuel cost: ${"%.2f".format(cost)}")
    println("Cost per km: ${"%.2f".format(costPerKm)}")
}
''',
            "output": "Distance: 350 km\nFuel needed: 22.75 L\nFuel cost: 2337.56\nCost per km: 6.68",
            "explain": r'''
- `distanceKm * litresPer100Km` is `Int * Double`, so the result is a `Double` (2275.0); divided by 100 it is 22.75.
- 22.75 * 102.75 = 2337.5625, shown as 2337.56.
- 2337.5625 / 350 is about 6.679, shown with two decimals as 6.68.
''',
        },
    ],
}

QUIZ = {
    "title": "Quiz: variables, types and operators",
    "minutes": 20,
    "body": r'''
## Learning objectives

This quiz checks that you can:

- choose between `val`, `var` and `const val`,
- predict the result of arithmetic with different number types,
- explain string equality and type conversion.
''',
    "quiz": [
        {"type": "mcq", "q": "Which declaration is correct for a value that never changes after it is set?",
         "options": ["var rate = 0.07", "val rate = 0.07", "let rate = 0.07", "const rate = 0.07"], "answer": 1,
         "explain": "`val` declares a read-only variable. `let` is not a declaration keyword, and `const` must be followed by `val`."},
        {"type": "output", "q": "What does this print?", "code": "fun main() {\n    println(7 / 2)\n    println(7 / 2.0)\n    println(7 % 3)\n}",
         "answer": "3\n3.5\n1", "explain": "Two `Int`s give integer division; one `Double` operand gives 3.5; 7 % 3 is 1."},
        {"type": "truefalse", "q": "`val list = mutableListOf(1); list.add(2)` compiles.", "answer": True,
         "explain": "`val` fixes the reference, not the contents of the mutable list."},
        {"type": "mcq", "q": "What is the inferred type of `val n = 3_000_000_000`?",
         "options": ["Int", "Long", "Double", "It does not compile"], "answer": 1,
         "explain": "The value does not fit in an `Int`, so the literal is a `Long`."},
        {"type": "fill", "q": "To convert the `Double` 9.6 to the nearest `Int` (10) you call `9.6.______()` after importing it from `kotlin.math`.",
         "answer": "roundToInt", "explain": "`toInt()` would truncate to 9; `roundToInt()` rounds."},
        {"type": "multi", "q": "Which expressions evaluate to `true`? (choose all)",
         "options": ['"abc" == "ABC".lowercase()', "0.1 + 0.2 == 0.3", "15 in 10..20", "'7'.isDigit()"], "answer": [0, 2, 3],
         "explain": "Strings compare by content; `0.1 + 0.2` is 0.30000000000000004, not 0.3; 15 is in the range; `'7'` is a digit."},
        {"type": "debug", "q": "This should print 5000000000 but prints 705032704. Fix it.",
         "code": "val units = 5\nval perUnit = 1_000_000_000\nprintln(units * perUnit)",
         "answer": "Convert before multiplying: println(units.toLong() * perUnit)",
         "explain": "`Int * Int` overflows; converting one operand to `Long` makes the multiplication 64-bit."},
        {"type": "output", "q": "What does this print?", "code": "fun main() {\n    var x = 3\n    val y = x++ + 10\n    println(\"$x $y\")\n}",
         "answer": "4 13", "explain": "Postfix `x++` yields the old value 3 (so y = 13) and then increments x to 4."},
        {"type": "short", "q": "Why do banking applications avoid `Double` for money, and what do they use instead?",
         "answer": "Double stores binary approximations of decimal fractions, so sums like 0.1 + 0.2 are slightly wrong; they store whole numbers of the smallest unit (Long cents/paise) or use BigDecimal.",
         "explain": "Rounding errors accumulate over many operations; integers and BigDecimal represent decimal amounts exactly."},
        {"type": "mcq", "q": "What does `\"12\" + 3` evaluate to?", "options": ["15", "\"123\"", "A compile error", "\"15\""], "answer": 1,
         "explain": "With a `String` on the left, `+` concatenates the text form of the right operand."},
    ],
}

ASSIGNMENT = {
    "title": "Assignment: shopping bill calculator",
    "minutes": 75,
    "body": r'''
## Learning objectives

This assignment checks that you can:

- store money safely as whole numbers of the smallest unit,
- apply percentages with integer arithmetic and correct rounding,
- format aligned output using `/`, `%`, `padStart` and `padEnd`.
''',
    "assignment": {
        "title": "Shopping bill calculator",
        "brief": r'''
Write a program that prints the bill for a small shopping basket of three items. Prices are stored in **paise**
(1 rupee = 100 paise) as `Int`s so that every calculation is exact. The bill applies a 5% discount to the subtotal
and then an 18% tax (GST) on the discounted amount, rounded to the nearest paisa (halves rounded up), and prints
an aligned table.
''',
        "requirements": [
            "Store each item's name, unit price in paise and quantity in `val`s (Rice 6550 x 2, Milk 2800 x 3, Soap 4500 x 4).",
            "Compute each line amount, the subtotal, the 5% discount (integer arithmetic, truncated), the discounted amount and the 18% GST rounded half up with integer arithmetic (`(x * 18 + 50) / 100`).",
            "Write a one-line function `rupees(paise: Int): String` that formats paise as rupees with exactly two decimals using `/`, `%` and `padStart` (no floating point).",
            "Print a header row and one row per item with columns of widths 10, 4, 10 and 10 (name left-aligned, numbers right-aligned).",
            "Print a separator line of 34 dashes, then Subtotal, Discount 5% (shown with a minus sign), GST 18% and Total rows aligned to the same right edge.",
            "Print the total number of items in the basket.",
        ],
        "rubric": [
            ("Correct line amounts and subtotal", 15),
            ("Discount and GST computed with integer arithmetic and correct rounding", 20),
            ("rupees() formats any amount correctly, including values below 10 paise", 15),
            ("Table columns aligned exactly as specified", 20),
            ("Total and item count correct", 10),
            ("Meaningful val names, no var where val suffices", 10),
            ("Code readability and comments for the money rules", 10),
        ],
        "hints": [
            "13100 paise is 131 rupees and 0 paise: `13100 / 100` and `13100 % 100`.",
            "`5.toString().padStart(2, '0')` gives `05`.",
            "Adding 50 before dividing by 100 rounds to the nearest whole number for non-negative values.",
        ],
        "solution": {
            "name": "Shopping bill",
            "source": r'''
// Formats an amount in paise as rupees with two decimals, without floating point.
fun rupees(paise: Int): String = "${paise / 100}." + (paise % 100).toString().padStart(2, '0')

fun main() {
    val name1 = "Rice"
    val price1 = 6550
    val qty1 = 2
    val name2 = "Milk"
    val price2 = 2800
    val qty2 = 3
    val name3 = "Soap"
    val price3 = 4500
    val qty3 = 4

    val amount1 = price1 * qty1
    val amount2 = price2 * qty2
    val amount3 = price3 * qty3
    val subtotal = amount1 + amount2 + amount3

    val discount = subtotal * 5 / 100          // 5%, truncated
    val discounted = subtotal - discount
    val gst = (discounted * 18 + 50) / 100     // 18%, rounded half up
    val total = discounted + gst

    println("Item".padEnd(10) + "Qty".padStart(4) + "Price".padStart(10) + "Amount".padStart(10))
    println(name1.padEnd(10) + qty1.toString().padStart(4) + rupees(price1).padStart(10) + rupees(amount1).padStart(10))
    println(name2.padEnd(10) + qty2.toString().padStart(4) + rupees(price2).padStart(10) + rupees(amount2).padStart(10))
    println(name3.padEnd(10) + qty3.toString().padStart(4) + rupees(price3).padStart(10) + rupees(amount3).padStart(10))
    println("-".repeat(34))
    println("Subtotal".padEnd(24) + rupees(subtotal).padStart(10))
    println("Discount 5%".padEnd(24) + ("-" + rupees(discount)).padStart(10))
    println("GST 18%".padEnd(24) + rupees(gst).padStart(10))
    println("Total".padEnd(24) + rupees(total).padStart(10))
    println("Items in basket: ${qty1 + qty2 + qty3}")
}
''',
            "output": "Item       Qty     Price    Amount\nRice         2     65.50    131.00\nMilk         3     28.00     84.00\nSoap         4     45.00    180.00\n----------------------------------\nSubtotal                    395.00\nDiscount 5%                 -19.75\nGST 18%                      67.55\nTotal                       442.80\nItems in basket: 9",
            "explain": r'''
- Line amounts: 13100, 8400 and 18000 paise; subtotal 39500 paise (395.00).
- Discount: 39500 * 5 / 100 = 1975 (19.75); discounted amount 37525.
- GST: 37525 * 18 = 675450; adding 50 and dividing by 100 gives 6755 (67.55), the correctly rounded value of 6754.5.
- Total: 37525 + 6755 = 44280 (442.80).
- `rupees` splits paise into whole rupees (`/ 100`) and the remainder (`% 100`), padded to two digits.
''',
        },
    },
}

MODULE = {
    "title": "Variables, Data Types and Operators",
    "description": "Read-only and mutable variables, type inference, numbers, characters, booleans and strings, operators, precedence and explicit type conversion.",
    "sections": [
        {"title": "Concepts", "description": "Variables, basic types, operators and conversions.", "lessons": [L_VARS, L_TYPES, L_OPS]},
        {"title": "Practice", "description": "Graded exercises with solutions.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and programming assignment.", "lessons": [QUIZ, ASSIGNMENT]},
    ],
}
