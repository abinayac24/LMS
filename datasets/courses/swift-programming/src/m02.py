from h import C, Q, L, S, M
import links as K

L1 = L("Constants and Variables with let and var", 35, r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare constants with `let` and variables with `var`,
- decide which one to use and explain why Swift prefers `let`,
- initialise a constant later, exactly once,
- follow Swift's naming conventions.

## Two keywords, one rule

A program needs to remember values. Swift gives you two ways to name a value:

```swift
let maximumLoginAttempts = 3   // a constant: can never change
var currentAttempt = 0         // a variable: can be changed
```

| Keyword | Can the value change? | Typical use |
|---------|-----------------------|-------------|
| `let` | No, it is set once | configuration, results of calculations, anything you do not need to modify |
| `var` | Yes, any number of times | counters, running totals, state that evolves |

Trying to change a constant is a compile-time error:

```swift
let pi = 3.14159
pi = 3.0   // error: cannot assign to value: 'pi' is a 'let' constant
```

The rule of thumb is **use `let` by default and switch to `var` only when you need to change the value**. The compiler even helps: if you declare a `var` and never change it, it warns "variable was never mutated; consider changing to 'let' constant". Constants make code easier to read, because a reader knows that the value seen on one line is the same everywhere after it.

## Changing a variable

A variable keeps its type for its whole life; only the value changes:

```swift
var score = 0
score = 10          // fine
score += 5          // compound assignment: score = score + 5
score = "ten"       // error: a String cannot be assigned to an Int variable
```

## Declaring several values

You can declare several constants or variables on one line, separated by commas, but use this sparingly; one declaration per line is easier to read.

```swift
var x = 0, y = 0, z = 0
```

## Initialising later

A constant does not have to receive its value on the same line, as long as the compiler can prove that it is set **exactly once before it is used**. This is useful when the value depends on a condition:

```swift
let message: String
if hour < 12 {
    message = "Good morning"
} else {
    message = "Good afternoon"
}
```

You must write the type (`: String`) because there is no value to infer it from. If some path could leave `message` unset, or set it twice, the program does not compile.

## Naming rules and conventions

- Names can contain letters, digits and underscores, and most Unicode characters, but cannot start with a digit or contain spaces or operators.
- Swift uses **lowerCamelCase** for constants, variables and functions (`totalPrice`, `isLoggedIn`) and **UpperCamelCase** for types (`Int`, `ShoppingCart`).
- Prefer clear names over short ones: `elapsedSeconds` instead of `es`. The Swift API Design Guidelines (linked below) put clarity at the point of use first.
- Booleans read well as assertions: `isEmpty`, `hasAccess`, `canEdit`.

## Scope

A name is visible from its declaration to the end of the block (`{ ... }`) it was declared in. Inside an inner block you may declare a new constant with the same name as an outer one; this *shadows* the outer one until the inner block ends. Shadowing is legal but easily confusing, so use it deliberately (module 4 shows the common, deliberate use with `if let`).

## Common mistakes

- **Declaring everything with `var`.** It works, but you lose the guarantee that values stay fixed, and the compiler warns. Start with `let`.
- **Using a variable before giving it a value.** `var total: Int` followed by `print(total)` is an error: Swift never lets you read an uninitialised value.
- **Reusing one variable for unrelated things.** A variable named `temp` that first holds a price and later a name cannot even compile if the types differ, and is confusing when they do not. Make two names.
''', code=[
    C("Constants, variables and compound assignment", r'''
let maxScore = 100
var score = 0
score += 10
score = score * 2
print("Score:", score)
print("Remaining:", maxScore - score)

var greeting = "Hello"
greeting += ", world"
print(greeting)
''', r'''
Score: 20
Remaining: 80
Hello, world
''', r'''
- `maxScore` never changes, so it is a `let` constant.
- `score` starts at 0, becomes 10 with `+=`, then 20 with `score * 2`.
- `print("Score:", score)` prints two values separated by a space.
- `+=` also works on strings: it appends text to the end of `greeting`.
'''),
    C("A constant initialised later", r'''
let hour = 14
let message: String
if hour < 12 {
    message = "Good morning"
} else if hour < 18 {
    message = "Good afternoon"
} else {
    message = "Good evening"
}
print(message)
''', r'''
Good afternoon
''', r'''
- `let message: String` declares the constant and its type but gives no value yet.
- Every branch of the `if` assigns `message` exactly once, so the compiler accepts it.
- `14 < 12` is false, `14 < 18` is true, so the second branch runs.
'''),
], links=[K.BASICS, K.API_GUIDELINES])

L2 = L("Numbers, Booleans and Type Conversion", 45, r'''
## Learning objectives

By the end of this lesson you will be able to:

- choose between `Int`, `Double`, `Float` and the sized integer types,
- use `Bool` values,
- convert between numeric types explicitly,
- convert text to numbers safely,
- explain why floating-point results can look surprising.

## Swift is statically and strongly typed

Every value has a type that the compiler knows before the program runs. Swift never converts between types silently: adding an `Int` to a `Double` is an error until you convert one of them yourself. This prevents a whole class of bugs where precision is lost without anyone noticing.

## Integers

| Type | Size | Range |
|------|------|-------|
| `Int` | 64 bits on 64-bit platforms | about -9.2 quintillion to +9.2 quintillion |
| `Int8`, `Int16`, `Int32`, `Int64` | fixed | e.g. `Int8` is -128 to 127 |
| `UInt`, `UInt8` ... `UInt64` | fixed, no sign | e.g. `UInt8` is 0 to 255 |

Use **`Int`** for whole numbers unless you have a concrete reason (a file format, a hardware register) to use a sized type. Every integer type has `min` and `max` properties.

Integer literals can be written with underscores for readability (`1_000_000`) and in other bases: `0b1010` (binary), `0o17` (octal), `0xFF` (hexadecimal).

### Integer division and remainder

Dividing two integers gives an integer: the fractional part is discarded (truncated toward zero). `%` gives the remainder.

```swift
7 / 2    // 3
7 % 2    // 1
-7 / 2   // -3
```

### Overflow is an error

If an arithmetic result does not fit, Swift **stops the program** with a runtime error instead of silently wrapping around. When you really want wrap-around arithmetic (hashing, checksums), use the overflow operators `&+`, `&-`, `&*`.

## Floating-point numbers

| Type | Precision | Use |
|------|-----------|-----|
| `Double` | about 15-16 decimal digits | the default for fractional numbers |
| `Float` | about 6-7 decimal digits | graphics, large arrays where memory matters |

A literal with a decimal point, like `1.5`, is a `Double` unless you say otherwise. Floating-point values are stored in binary, so most decimal fractions are approximations: `0.1 + 0.2` prints `0.30000000000000004`. Never use `Double` for money; store amounts as whole cents in an `Int` (the capstone project does this).

Useful members: `rounded()`, `rounded(.down)`, `squareRoot()`, `Double.pi`, `isNaN`.

## Booleans

`Bool` has exactly two values, `true` and `false`. Conditions in `if` and `while` must be `Bool`: unlike C, an integer is not accepted as a condition (`if 1 { }` does not compile).

## Converting between types

Conversion is always written as the target type followed by the value in parentheses:

| Expression | Result | Note |
|-----------|--------|------|
| `Double(7)` | `7.0` | |
| `Int(3.99)` | `3` | truncates toward zero |
| `Int(-3.7)` | `-3` | truncates toward zero |
| `Int((3.7).rounded())` | `4` | round first if you want rounding |
| `String(42)` | `"42"` | |
| `Int("42")` | `Optional(42)` | text may not be a number, so the result is optional |
| `Int("forty")` | `nil` | |

`Int("...")` returns an *optional* `Int?` because conversion can fail. Module 4 covers optionals fully; for now use `if let number = Int(text) { ... }` to run code only when the conversion succeeded.

## Common mistakes

- **Mixing types in arithmetic.** `let total = count * price` fails when `count` is `Int` and `price` is `Double`. Write `Double(count) * price`.
- **Expecting `Int(2.9)` to be 3.** Conversion truncates; round explicitly.
- **Comparing floating-point values with `==` after calculations.** `0.1 + 0.2 == 0.3` is `false`. Compare with a tolerance: `abs(a - b) < 0.000001`.
- **Using `Float` "to save memory" in ordinary code.** The precision loss is rarely worth it; use `Double`.
''', code=[
    C("Numeric types and their ranges", r'''
let age: Int = 36
let height: Double = 1.68
let ratio: Float = 3.14159
let isStudent: Bool = false
print(age, height, ratio, isStudent)
print(Int.min, Int.max)
print(Int8.min, Int8.max, UInt8.max)
print(type(of: age), type(of: height), type(of: ratio), type(of: isStudent))
let population = 8_100_000
print(population, 0xFF, 0b1010)
''', r'''
36 1.68 3.14159 false
-9223372036854775808 9223372036854775807
-128 127 255
Int Double Float Bool
8100000 255 10
''', r'''
- Each constant has an explicit type annotation after the colon.
- `Int.min` and `Int.max` show the 64-bit range of `Int` on the platforms Swift supports today.
- `type(of:)` returns the type of a value; printing it shows the type's name.
- Underscores in `8_100_000` are only for readability. `0xFF` is 255 in hexadecimal and `0b1010` is 10 in binary.
'''),
    C("Division, conversion and floating point", r'''
let apples = 7
let people = 2
print(apples / people)
print(apples % people)
print(Double(apples) / Double(people))
print(Int(3.99), Int(-3.7), Int((3.7).rounded()))
print(0.1 + 0.2)
print(abs((0.1 + 0.2) - 0.3) < 0.000001)

let wrapped = Int8.max &+ 1
print(wrapped)

let text = "42"
if let number = Int(text) {
    print("Parsed \(number), next is \(number + 1)")
}
let bad = Int("forty-two")
print(bad == nil)
''', r'''
3
1
3.5
3 -3 4
0.30000000000000004
true
-128
Parsed 42, next is 43
true
''', r'''
- `7 / 2` with two `Int` values is 3 (truncated) and `7 % 2` is the remainder 1.
- Converting both to `Double` first gives the exact 3.5.
- `Int(3.99)` is 3 and `Int(-3.7)` is -3 because conversion truncates toward zero; `(3.7).rounded()` is 4.0, then converted to 4.
- `0.1 + 0.2` shows the binary approximation; comparing with a tolerance gives the expected `true`.
- `Int8.max &+ 1` wraps around to -128 because `&+` is the overflow operator. Plain `+` would stop the program.
- `Int("42")` succeeds, so the `if let` block runs; `Int("forty-two")` is `nil`.
'''),
], links=[K.BASICS, K.OPERATORS])

L3 = L("Type Inference, Annotations, Tuples and Type Aliases", 40, r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain how Swift infers types and when you must write them,
- group related values in tuples, with or without labels,
- decompose a tuple into separate constants,
- give an existing type a clearer name with `typealias`.

## Type inference

When you write `let count = 10`, you never said "Int", yet `count` is an `Int`. The compiler *infers* the type from the initial value:

| Literal | Inferred type |
|---------|---------------|
| `10` | `Int` |
| `10.0` | `Double` |
| `"ten"` | `String` |
| `true` | `Bool` |
| `[1, 2, 3]` | `[Int]` (array of Int) |

Inference happens once, at compile time. The program is exactly as strictly typed as if you had written the type yourself.

## Type annotations

You write the type explicitly with a colon when:

- there is no initial value (`let message: String`),
- you want a different type from the one the literal suggests (`let ratio: Double = 3` makes `3.0`; `let small: UInt8 = 200`),
- it makes the code clearer to the reader, for example for a public property.

```swift
let width: Double = 3       // 3.0, not the Int 3
let tag: Character = "A"    // a single Character instead of a String
```

## Tuples

A *tuple* groups a fixed number of values, possibly of different types, into one compound value. It is ideal for returning two or three related values from a function without defining a type.

```swift
let point = (3, 4)                          // type (Int, Int)
let response = (code: 404, message: "Not Found")   // labelled elements
```

Access elements by position (`point.0`) or by label (`response.code`). You can also *decompose* a tuple into separate constants, using `_` to ignore an element:

```swift
let (x, y) = point
let (status, _) = response
```

Tuples can be compared with `==` and `<` (element by element, left to right) when their elements can. For anything more than a few values, or anything you pass around widely, define a `struct` instead (module 9): it has a name, documentation and methods.

## Type aliases

`typealias` gives an existing type another name. It creates no new type: a `Celsius` is still a `Double` and can be mixed with any `Double`. Its value is readability.

```swift
typealias Celsius = Double
typealias Coordinate = (latitude: Double, longitude: Double)
```

## Characters and strings briefly

A `String` is a sequence of `Character` values. A string literal of one character is a `String` unless you annotate it as `Character`. Module 3 covers strings in detail.

## Common mistakes

- **Expecting `let x = 3` to be a `Double` later.** It is an `Int` forever. Write `3.0` or annotate the type.
- **Using tuples as a replacement for structs.** Long tuples like `(String, Int, Double, Bool)` are unreadable at the point of use. Use a struct.
- **Believing `typealias` adds safety.** It does not; two aliases of `Double` are interchangeable. Module 9 shows how a small struct gives real type safety.
''', code=[
    C("Inference, annotations and tuples", r'''
let count = 10
let width: Double = 3
let tag: Character = "A"
print(type(of: count), type(of: width), type(of: tag))
print(width)

let point = (3, 4)
print(point)
print(point.0, point.1)

let response = (code: 404, message: "Not Found")
print(response)
let (status, text) = response
print("\(status): \(text)")
print((1, "b") < (2, "a"))
''', r'''
Int Double Character
3.0
(3, 4)
3 4
(code: 404, message: "Not Found")
404: Not Found
true
''', r'''
- `count` is inferred as `Int`; `width` is annotated, so the literal 3 becomes the `Double` 3.0; `tag` is a `Character` only because of the annotation.
- Printing a tuple shows its elements in parentheses; labelled tuples show their labels and strings appear in quotes.
- `let (status, text) = response` decomposes the tuple into two constants.
- Tuples compare element by element: `1 < 2` decides the result, so the second elements are never compared.
'''),
    C("Type aliases for readability", r'''
typealias Celsius = Double
typealias Coordinate = (latitude: Double, longitude: Double)

let roomTemperature: Celsius = 21.5
let office: Coordinate = (latitude: 51.5, longitude: -0.12)
let warmer = roomTemperature + 2.0
print("Room: \(roomTemperature) C, warmer: \(warmer) C")
print("Office at \(office.latitude), \(office.longitude)")
''', r'''
Room: 21.5 C, warmer: 23.5 C
Office at 51.5, -0.12
''', r'''
- `Celsius` is just another name for `Double`, so it can be added to the `Double` literal `2.0`.
- `Coordinate` names a labelled tuple type; its elements are reached by label.
- Interpolating a `Double` prints its shortest exact form: `21.5`, `-0.12`.
'''),
], links=[K.BASICS])

P = L("Practice: Values, Types and Conversions", 50, r'''
## Learning objectives

- Choose between `let` and `var` and between numeric types.
- Convert values explicitly and parse numbers from text.
- Diagnose type errors.

## Beginner

**Exercise 1 - Rectangle.** Declare the width `7` and height `3` of a rectangle as constants and print its area and perimeter.

**Exercise 2 - Seconds.** Given `let totalSeconds = 3725`, print `1 h 2 min 5 s` using `/` and `%`.

## Intermediate

**Exercise 3 - Average.** Three test scores `72`, `85` and `90` are integers. Print their average as a `Double` (`82.33333333333333`) and rounded to the nearest whole number (`82`).

**Exercise 4 - Parse or default.** Two strings, `"18"` and `"abc"`, should be converted to `Int`. Print the parsed value, or `0` when parsing fails. (Use `if let` / `else`.)

## Advanced

**Exercise 5 - Byte limits.** Print the result of adding 1 to `UInt8.max` with the overflow operator, and explain why the plain `+` would stop the program.

## Debugging exercise

```swift
let price = 2.5
let quantity = 4
var total = price * quantity
print(total)
```

**What is wrong:** `price` is a `Double` and `quantity` an `Int`; Swift does not mix them, so `price * quantity` does not compile ("binary operator '*' cannot be applied to operands of type 'Double' and 'Int'"). Convert explicitly: `price * Double(quantity)`. Also, `total` never changes, so it should be `let` (the compiler would warn).

## Real-world scenario

A fitness app stores a user's height in centimetres as an `Int` and weight in kilograms as a `Double`. Compute the body mass index (weight divided by height in metres squared) and print it with one decimal place by rounding: multiply by 10, round, divide by 10. For 175 cm and 70 kg the result is `22.9`.

## Solutions
''', code=[
    C("Solution 1 and 2: rectangle and time", r'''
let width = 7
let height = 3
print("Area: \(width * height), perimeter: \(2 * (width + height))")

let totalSeconds = 3725
let hours = totalSeconds / 3600
let minutes = (totalSeconds % 3600) / 60
let seconds = totalSeconds % 60
print("\(hours) h \(minutes) min \(seconds) s")
''', r'''
Area: 21, perimeter: 20
1 h 2 min 5 s
''', r'''
- 3725 / 3600 = 1 hour; the remainder 125 seconds gives 2 minutes and 5 seconds.
'''),
    C("Solution 3 and 4: average and parsing", r'''
let scores = (72, 85, 90)
let sum = scores.0 + scores.1 + scores.2
let average = Double(sum) / 3.0
print(average)
print(Int(average.rounded()))

for text in ["18", "abc"] {
    if let value = Int(text) {
        print("\(text) -> \(value)")
    } else {
        print("\(text) -> 0")
    }
}
''', r'''
82.33333333333333
82
18 -> 18
abc -> 0
''', r'''
- The sum is 247; dividing by 3.0 gives 82.333..., printed with the precision `Double` needs.
- `rounded()` rounds to the nearest whole number before converting to `Int`.
- The `for` loop (module 5) tries both strings; `"abc"` fails to parse, so the `else` branch prints 0.
'''),
    C("Solution 5 and scenario: overflow and BMI", r'''
let wrapped = UInt8.max &+ 1
print("UInt8.max &+ 1 = \(wrapped)")

let heightCm = 175
let weightKg = 70.0
let heightM = Double(heightCm) / 100.0
let bmi = weightKg / (heightM * heightM)
let oneDecimal = (bmi * 10).rounded() / 10
print("BMI: \(oneDecimal)")
''', r'''
UInt8.max &+ 1 = 0
BMI: 22.9
''', r'''
- 255 &+ 1 wraps around to 0. With plain `+` the result 256 does not fit in a `UInt8`, which is an overflow, so Swift stops the program.
- 70 / (1.75 * 1.75) = 22.857..., times 10 = 228.57..., rounded = 229.0, divided by 10 = 22.9.
'''),
])

QZ = L("Quiz: Variables, Constants and Data Types", 20, r'''
## Learning objectives

- Check your understanding of `let`, `var`, numeric types, conversion, tuples and type inference.
''', quiz=[
    Q("mcq", "What happens when you compile `let a = 5` followed by `a = 6`?", 2,
      "`a` is a constant; assigning to it again is rejected by the compiler.",
      options=["a becomes 6", "a stays 5 silently", "A compile-time error", "A runtime crash"]),
    Q("output", "What does this print?", "`3 1`", "Integer division truncates (7 / 2 = 3); the remainder of 7 divided by 2 is 1.",
      code="print(7 / 2, 7 % 2)"),
    Q("truefalse", "Swift automatically converts an `Int` to a `Double` when you add them.", False,
      "Swift never converts numeric types implicitly; you must write `Double(x)`."),
    Q("fill", "The type inferred for `let ratio = 2.0` is ____.", "`Double`", "A literal with a decimal point is a `Double` by default."),
    Q("mcq", "What is the type of `Int(\"123\")`?", 1, "Conversion from text can fail, so it returns an optional `Int?`.",
      options=["Int", "Int? (optional Int)", "String", "Double"]),
    Q("output", "What does this print?", "`3 -3`", "Converting a `Double` to `Int` truncates toward zero.", code="print(Int(3.9), Int(-3.9))"),
    Q("multi", "Which declarations compile?", [0, 2, 3],
      "B fails because `3.5` is a `Double` and cannot initialise an `Int`. D compiles because the constant is assigned exactly once on every path.",
      options=["let x: Double = 3", "let y: Int = 3.5", "var z = \"hi\"; z += \"!\"", "let w: Int; w = 4"]),
    Q("debug", "Why does this not compile, and how do you fix it?", "`count` is `Int` and `price` is `Double`. Write `Double(count) * price`.",
      "Arithmetic operators require both operands to have the same type.", code="let count = 3\nlet price = 1.5\nlet total = count * price"),
    Q("short", "When must you write a type annotation?", "When there is no initial value to infer from, or when you want a type different from the one the literal would give (for example `let r: Double = 3`).",
      "Otherwise inference is enough, although annotations may still be added for clarity."),
    Q("output", "What does this print?", "`404 Not Found`", "Decomposition binds each tuple element to its own constant.",
      code='let r = (code: 404, text: "Not Found")\nlet (c, t) = r\nprint(c, t)'),
])

AS = L("Assignment: Unit Converter", 60, r'''
## Learning objectives

- Apply type annotations, explicit conversion, rounding and tuples in one program.
''', assignment={
    "title": "Unit converter report",
    "brief": "Write a program that converts a fixed list of measurements and prints a small report. Distances are given in whole kilometres (Int), temperatures in Celsius (Double) and a file size in bytes (Int).",
    "requirements": [
        "Convert 42 km to miles (1 km = 0.621371 miles) and print it rounded to two decimal places.",
        "Convert 21.5 and -5.0 degrees Celsius to Fahrenheit (F = C * 9 / 5 + 32) and print each with one decimal place.",
        "Convert 5_368_709_120 bytes to whole gibibytes (1 GiB = 1_073_741_824 bytes) and the remaining bytes, using integer division and remainder.",
        "Return the Fahrenheit values together with a label as a labelled tuple and print it with interpolation.",
        "Use `let` everywhere a value does not change and no implicit type mixing.",
    ],
    "rubric": [("Correct conversions", 35), ("Correct rounding to the requested precision", 20), ("Integer division and remainder used correctly", 15),
               ("Tuple used and decomposed", 15), ("Code style: let, naming, no warnings", 15)],
    "hints": ["Round to two places: `(value * 100).rounded() / 100`.", "`Double(km) * 0.621371` converts the Int before multiplying."],
    "solution": C("Unit converter", r'''
typealias Celsius = Double

let km = 42
let miles = Double(km) * 0.621371
let milesRounded = (miles * 100).rounded() / 100
print("\(km) km = \(milesRounded) miles")

let temperatures: [Celsius] = [21.5, -5.0]
for celsius in temperatures {
    let fahrenheit = celsius * 9 / 5 + 32
    let converted = (label: "\(celsius) C", value: (fahrenheit * 10).rounded() / 10)
    print("\(converted.label) = \(converted.value) F")
}

let bytes = 5_368_709_120
let gib = bytes / 1_073_741_824
let rest = bytes % 1_073_741_824
print("\(bytes) bytes = \(gib) GiB + \(rest) bytes")
''', r'''
42 km = 26.1 miles
21.5 C = 70.7 F
-5.0 C = 23.0 F
5368709120 bytes = 5 GiB + 0 bytes
''', r'''
- 42 * 0.621371 = 26.097582; times 100 is 2609.7582, rounded 2610.0, divided by 100 is 26.1 (Swift prints `26.1`, not `26.10`, because `Double` prints its shortest form).
- 21.5 * 9 / 5 + 32 = 70.7 and -5.0 gives 23.0. The literal `9` and `5` become `Double` because `celsius` is a `Double`.
- `converted` is a labelled tuple; its elements are read with `.label` and `.value`.
- 5_368_709_120 is exactly 5 GiB, so the remainder is 0.
'''),
})

MODULE = M("Variables, Constants and Data Types", "let and var, numeric types, Booleans, explicit conversion, type inference, tuples and type aliases.", [
    S("Concepts", "Storing and typing values.", [L1, L2, L3]),
    S("Practice", "Graded exercises on values and types.", [P]),
    S("Assessment", "Quiz and assignment.", [QZ, AS]),
])
