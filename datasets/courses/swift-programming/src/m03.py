from h import C, Q, L, S, M
import links as K

L1 = L("Arithmetic, Comparison and Logical Operators", 40, r'''
## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, compound assignment, comparison and logical operators,
- predict the result of an expression from operator precedence,
- write conditional expressions with the ternary operator,
- build closed, half-open and one-sided ranges.

## Operators and operands

An *operator* is a symbol that combines or checks values. `+` in `a + b` is a *binary infix* operator (two operands, written between them); `-` in `-a` is a *unary prefix* operator; `!` in `!isDone` is the logical NOT prefix operator.

## Arithmetic

| Operator | Meaning | `17 op 5` |
|----------|---------|-----------|
| `+` | addition | `22` |
| `-` | subtraction | `12` |
| `*` | multiplication | `85` |
| `/` | division (truncating for integers) | `3` |
| `%` | remainder | `2` |

The remainder takes the sign of the left operand: `-17 % 5` is `-2`. `+` also concatenates strings and arrays.

### Compound assignment

`a += b` is shorthand for `a = a + b`; the same exists for `-=`, `*=`, `/=`, `%=`. Compound assignment does not produce a value, so `let x = (a += 1)` is not useful and `if a += 1` is not allowed. Swift has **no `++` or `--` operators**; they were removed in Swift 3. Write `count += 1`.

## Comparison

`==`, `!=`, `<`, `>`, `<=`, `>=` produce a `Bool`. Strings compare by their characters (`"apple" < "banana"` is `true`), tuples element by element. Module 9 introduces `===`, which checks whether two class references point to the *same object*.

## Logical operators

| Operator | Name | True when |
|----------|------|-----------|
| `!a` | NOT | `a` is false |
| `a && b` | AND | both are true |
| `a \|\| b` | OR | at least one is true |

`&&` and `||` *short-circuit*: if the left side already decides the result, the right side is not evaluated. This lets you write `index < items.count && items[index] > 0` safely.

## The ternary conditional operator

`condition ? valueIfTrue : valueIfFalse` chooses between two values of the same type. Use it for short choices; nested ternaries quickly become unreadable, so switch to `if` or `switch` for anything longer.

## Precedence

When an expression mixes operators, higher precedence binds first:

| Precedence (high to low) | Operators |
|--------------------------|-----------|
| multiplicative | `*` `/` `%` |
| additive | `+` `-` |
| range formation | `...` `..<` |
| comparison | `==` `<` ... |
| logical AND | `&&` |
| logical OR | `\|\|` |
| ternary | `? :` |
| assignment | `=` `+=` ... |

So `2 + 3 * 4` is 14 and `a > 0 && b > 0 || c > 0` means `(a > 0 && b > 0) || c > 0`. Add parentheses whenever a reader might hesitate.

## Range operators

| Form | Example | Contains |
|------|---------|----------|
| closed | `1...5` | 1, 2, 3, 4, 5 |
| half-open | `0..<5` | 0, 1, 2, 3, 4 |
| one-sided | `2...`, `..<3` | from 2 onwards / everything below 3 (used for slicing) |

Ranges are values: they have `count`, `contains(_:)`, and they can be looped over (module 5). `stride(from:to:by:)` produces sequences with a step other than 1.

## Common mistakes

- **Writing `count++`.** It does not exist in Swift; use `count += 1`.
- **Using `=` in a condition.** `if a = 5` is a compile error in Swift (assignment returns no value), which protects you from a classic C bug. Use `==`.
- **Forgetting that `/` truncates for integers.** `1 / 2` is `0`. Convert to `Double` first.
- **Off-by-one ranges.** `0...items.count` goes one past the last index; use `0..<items.count` or, better, `items.indices`.
''', code=[
    C("Arithmetic, comparison and logic", r'''
let a = 17
let b = 5
print(a + b, a - b, a * b, a / b, a % b)
print(-a % b)

var x = 10
x += 5
x -= 3
x *= 2
x /= 4
print("x =", x)

print(a > b, a == b, a != b, "apple" < "banana")
let age = 20
let hasTicket = true
print(age >= 18 && hasTicket)
print(!hasTicket || age < 18)
let parity = a % 2 == 0 ? "even" : "odd"
print("\(a) is \(parity)")
print(2 + 3 * 4, (2 + 3) * 4)
''', r'''
22 12 85 3 2
-2
x = 6
true false true true
true
false
17 is odd
14 20
''', r'''
- Integer division `17 / 5` is 3 and the remainder is 2; `-17 % 5` keeps the sign of the left operand, -2.
- `x` goes 10 -> 15 -> 12 -> 24 -> 6 through the compound assignments.
- `!hasTicket` is false and `age < 18` is false, so the OR is false.
- The ternary picks `"odd"` because `17 % 2` is 1.
- Multiplication binds tighter than addition: 2 + 12 = 14, but the parentheses force 5 * 4 = 20.
'''),
    C("Ranges and strides", r'''
let closed = 1...5
let halfOpen = 0..<5
print(closed, closed.count, halfOpen.count)
print(closed.contains(5), halfOpen.contains(5))
print(Array(closed))
print(Array(stride(from: 0, to: 10, by: 3)))
print(Array(stride(from: 10, through: 0, by: -5)))

let values = [10, 20, 30, 40]
print(values[2...], values[..<2], values[1...2])
''', r'''
1...5 5 5
true false
[1, 2, 3, 4, 5]
[0, 3, 6, 9]
[10, 5, 0]
[30, 40] [10, 20] [20, 30]
''', r'''
- Both ranges have five elements; only the closed one includes 5.
- `Array(range)` turns the range into an array so you can see every element.
- `stride(from:to:by:)` excludes the end (10 is not reached); `stride(from:through:by:)` includes it and can count down with a negative step.
- One-sided ranges slice an array: from index 2 to the end, everything before index 2, and indexes 1 to 2.
'''),
], links=[K.OPERATORS])

L2 = L("Strings and Characters in Depth", 45, r'''
## Learning objectives

By the end of this lesson you will be able to:

- write single-line, multi-line and raw string literals with escapes,
- explain why `String` uses `String.Index` instead of integer positions,
- read characters at positions and take substrings,
- iterate over a string and count characters correctly with Unicode text.

## String literals

```swift
let single = "One line"
let quote = "She said \"hi\""        // escaped double quote
let path = "C:\\Users\\ada"           // escaped backslash
let lines = "first\nsecond"           // \n is a newline, \t a tab
let raw = #"No \(interpolation) and no \n escapes"#   // raw string
```

A **multi-line string** starts and ends with three double quotes on their own lines. The indentation of the closing `"""` is removed from every line, so you can indent the literal with your code:

```swift
let poem = """
    Roses are red,
      violets are blue.
    """
```

`poem` contains `Roses are red,` and `  violets are blue.` (the extra two spaces are kept).

## Strings are values

`String` is a *value type*: assigning a string to another constant or passing it to a function gives an independent copy (Swift makes this efficient by copying only when one side is modified). A `let` string can never change; a `var` string can be appended to with `+=` or `append`.

## Characters and Unicode

A `String` is a collection of `Character` values, and a `Character` is what a human sees as one letter, even when it is built from several Unicode scalars. That is why:

```swift
"café".count          // 4 characters
"café".utf8.count     // 5 bytes in UTF-8 (é takes two)
```

Because characters have different sizes in memory, Swift cannot jump to "the 3rd character" in constant time, and it does not let you write `text[2]`. Instead positions are `String.Index` values:

| Expression | Meaning |
|-----------|---------|
| `s.startIndex` | position of the first character |
| `s.endIndex` | position *after* the last character (not a valid subscript) |
| `s.index(after: i)` / `s.index(before: i)` | neighbouring positions |
| `s.index(s.startIndex, offsetBy: n)` | the position n characters from the start |
| `s[i]` | the `Character` at position `i` |
| `s[i...]`, `s[..<i]` | a `Substring` |

Convenience properties: `s.first`, `s.last` (optionals, because the string may be empty), `s.isEmpty`.

## Substrings

Slicing a string returns a `Substring`, which shares memory with the original. That is fast, but you should convert it with `String(sub)` before storing it for a long time, otherwise the whole original string stays in memory.

## Iterating

`for ch in text { ... }` visits every `Character` in order. `text.reversed()` gives the characters back to front; wrap it in `String(...)` to get a string.

## Building strings

- Concatenation: `"a" + "b"`, `s += "c"`, `s.append("d")`.
- Interpolation: `"\(name) is \(age)"`.
- Repetition: `String(repeating: "-", count: 10)`.
- From characters: `String(["a", "b"] as [Character])`, or from a `Character`: `String(ch)`.

## Common mistakes

- **Subscripting with an Int.** `name[0]` does not compile. Use `name.first` or `name[name.startIndex]`.
- **Using `endIndex` as a subscript.** It points past the last character; `s[s.endIndex]` crashes. Use `s.index(before: s.endIndex)`.
- **Assuming `count` is the number of bytes.** Use `utf8.count` for bytes (for example for a network protocol limit).
- **Keeping substrings around.** Convert with `String(...)` before storing.
''', code=[
    C("Literals, escapes and multi-line strings", r'''
let quote = "She said \"hi\""
let path = "C:\\Users\\ada"
let raw = #"No \(interpolation) here"#
print(quote)
print(path)
print(raw)

let poem = """
    Roses are red,
      violets are blue.
    """
print(poem)
print("café".count, "café".utf8.count)
''', r'''
She said "hi"
C:\Users\ada
No \(interpolation) here
Roses are red,
  violets are blue.
4 5
''', r'''
- `\"` puts a double quote inside a string and `\\` a single backslash.
- In a raw string `#"..."#`, backslashes are ordinary characters, so `\(interpolation)` is printed literally.
- The closing `"""` is indented by four spaces, so four spaces are removed from each line; the second line keeps its two extra spaces.
- `é` is one `Character` but two UTF-8 bytes.
'''),
    C("Indexes, substrings and iteration", r'''
let word = "Swift"
print(word.count, word.uppercased(), word.lowercased())
print(word.hasPrefix("Sw"), word.hasSuffix("ft"))

let first = word[word.startIndex]
let second = word[word.index(after: word.startIndex)]
let last = word[word.index(before: word.endIndex)]
print(first, second, last)

let third = word.index(word.startIndex, offsetBy: 2)
let tail = word[third...]
print(tail, type(of: tail))
print(String(word.reversed()))

var spaced = ""
for ch in word {
    spaced += String(ch) + " "
}
print(spaced + "|")
''', r'''
5 SWIFT swift
true true
S w t
ift Substring
tfiwS
S w i f t |
''', r'''
- `uppercased()` and `lowercased()` return new strings; `word` itself is unchanged.
- `startIndex`, `index(after:)` and `index(before: endIndex)` give the first, second and last characters.
- `word[third...]` is a `Substring` starting at offset 2: `ift`.
- `reversed()` produces the characters back to front; `String(...)` turns them into a string.
- The loop appends each character and a space, so the result ends with a space before the `|`.
'''),
], links=[K.STRINGS])

L3 = L("Practical String Processing", 45, r'''
## Learning objectives

By the end of this lesson you will be able to:

- split text into parts and join parts back together,
- search text with `contains`, `hasPrefix`, `firstIndex(of:)`,
- classify characters (letters, digits, whitespace),
- use a few Foundation helpers (`replacingOccurrences`, `trimmingCharacters`) and know when they need `import Foundation`,
- pad text into columns with your own small helper.

## Standard library versus Foundation

The standard library has most of what you need: `split`, `joined`, `contains`, `hasPrefix`, `uppercased`, `reversed`, `filter`. Some popular helpers come from **Foundation**, which you add with `import Foundation` at the top of the file:

| Helper | Library |
|--------|---------|
| `split(separator:)`, `joined(separator:)` | standard library |
| `contains(_:)` with a substring | standard library (Swift 5.7 and later); Foundation for older toolchains |
| `replacingOccurrences(of:with:)` | Foundation |
| `trimmingCharacters(in: .whitespaces)` | Foundation |
| `components(separatedBy:)` | Foundation |
| `String(format: "%.2f", value)` | Foundation |

Foundation is available on macOS, Linux and Windows, so importing it is fine in command-line programs.

## Splitting and joining

`text.split(separator: ",")` returns an array of `Substring`. By default it **drops empty pieces**; pass `omittingEmptySubsequences: false` when empty fields matter (as in CSV data). `array.joined(separator: ", ")` does the reverse for an array of strings.

## Searching

- `text.contains("ell")` checks for a substring; `text.contains(where: { $0.isNumber })` checks characters.
- `text.firstIndex(of: "@")` gives the position of a character as an optional index.
- `hasPrefix` / `hasSuffix` check the start and end.

## Classifying characters

`Character` has properties that understand Unicode: `isLetter`, `isNumber`, `isWhitespace`, `isUppercase`, `isLowercase`, `isPunctuation`. They work for any language, not only ASCII.

## Formatting into columns

Many command-line programs print aligned tables. Padding is simple to write yourself:

```swift
let name = "Tea"
let padded = name + String(repeating: " ", count: max(0, 10 - name.count))
```

Later, in module 6, you will turn this into a reusable function. For numbers with a fixed number of decimals, `String(format: "%.2f", value)` from Foundation is the usual tool.

## Comparing strings

`==` compares by *canonical equivalence*: two strings that look the same are equal even if they are built from different Unicode scalars. For case-insensitive comparison, compare `a.lowercased() == b.lowercased()`.

## Common mistakes

- **Forgetting that `split` drops empty fields.** `"a,,b".split(separator: ",")` has 2 parts, not 3.
- **Storing `Substring` values in arrays you keep.** Map them to `String` first: `parts.map(String.init)` or `parts.map { String($0) }`.
- **Calling a Foundation method without `import Foundation`.** The compiler reports "value of type 'String' has no member 'replacingOccurrences'". Add the import.
- **Treating `isNumber` as "is an ASCII digit".** It is also true for other numeric characters such as `½`. Use `ch.isASCII && ch.isNumber` (or `wholeNumberValue`) when you need 0-9.
''', code=[
    C("Splitting, joining, searching and classifying", r'''
let csv = "apple,banana,,cherry"
let parts = csv.split(separator: ",")
let all = csv.split(separator: ",", omittingEmptySubsequences: false)
print(parts.count, all.count)
print(parts.map { String($0) })
print(["one", "two", "three"].joined(separator: " + "))

let email = "ada@example.com"
if let at = email.firstIndex(of: "@") {
    print("user:", email[..<at])
    print("domain:", email[email.index(after: at)...])
}

let text = "Swift 5.10 is here!"
var letters = 0
var digits = 0
var spaces = 0
var others = 0
for ch in text {
    if ch.isLetter {
        letters += 1
    } else if ch.isNumber {
        digits += 1
    } else if ch.isWhitespace {
        spaces += 1
    } else {
        others += 1
    }
}
print("letters \(letters), digits \(digits), spaces \(spaces), others \(others)")
''', r'''
3 4
["apple", "banana", "cherry"]
one + two + three
user: ada
domain: example.com
letters 11, digits 3, spaces 3, others 2
''', r'''
- The default split drops the empty field between the two commas (3 parts); with `omittingEmptySubsequences: false` it is kept (4 parts).
- `map { String($0) }` converts each `Substring` to a `String`; printing an array of strings shows them in quotes.
- `firstIndex(of: "@")` returns an optional index; the slices before and after it are the user and domain.
- The loop classifies all 19 characters: 11 letters (Swift, is, here), 3 digits (5, 1, 0), 3 spaces and 2 others (`.` and `!`).
'''),
    C("Foundation helpers and column padding", r'''
import Foundation

let messy = "   Hello, Swift World   "
let trimmed = messy.trimmingCharacters(in: .whitespaces)
print("[\(trimmed)]")
print(trimmed.replacingOccurrences(of: "World", with: "Learners"))
print(trimmed.contains("Swift"), trimmed.lowercased().contains("hello"))

let items = ["Tea", "Sandwich", "Cake"]
let prices = [2.5, 6.75, 3.0]
for i in 0..<items.count {
    let name = items[i]
    let padded = name + String(repeating: " ", count: 10 - name.count)
    print(padded + String(format: "%6.2f", prices[i]))
}
''', r'''
[Hello, Swift World]
Hello, Swift Learners
true true
Tea         2.50
Sandwich    6.75
Cake        3.00
''', r'''
- `trimmingCharacters(in: .whitespaces)` removes spaces at both ends; the brackets show where the string starts and ends.
- `replacingOccurrences(of:with:)` returns a new string with every occurrence replaced.
- Lowercasing first makes the second `contains` check case-insensitive.
- Each name is padded to 10 characters. `%6.2f` formats a number with two decimals in a field 6 characters wide, so `2.50` gets two leading spaces.
'''),
], links=[K.STRINGS, K.FOUNDATION])

P = L("Practice: Operators and Text Processing", 55, r'''
## Learning objectives

- Combine operators correctly and predict their results.
- Process text with indexes, splitting and character classification.
- Debug a string index mistake.

## Beginner

**Exercise 1 - Even or odd table.** For the numbers 1 to 6, print `n is even` or `n is odd` using `%` and the ternary operator.

**Exercise 2 - Initials.** Given `"Grace Brewster Hopper"`, print the initials `GBH`.

## Intermediate

**Exercise 3 - Palindrome check.** Decide whether `"Never odd or even"` is a palindrome when spaces and case are ignored. Print `true` or `false`.

**Exercise 4 - Vowel counter.** Count the vowels in `"Programming in Swift"` (a, e, i, o, u, either case).

## Advanced

**Exercise 5 - Caesar cipher.** Shift every lowercase letter of `"hello swift"` three places forward in the alphabet, wrapping `z` to `c`, leaving other characters unchanged. Expected: `khoor vzliw`. Hint: `Character` has `asciiValue` (an optional `UInt8`), and `Character(UnicodeScalar(value))` makes a character from a byte.

## Debugging exercise

```swift
let name = "Swift"
let last = name[name.endIndex]
print(last)
```

**What is wrong:** `endIndex` is the position *after* the last character, so this subscript is out of bounds and the program stops with a fatal error at run time. Use `name[name.index(before: name.endIndex)]` or, safer, `name.last`, which is optional and `nil` for an empty string.

## Real-world scenario

A sign-up form receives the username `"  Ada_Lovelace99 "`. The rules: trim spaces, 3 to 15 characters, only letters, digits and underscores, must start with a letter. Solution 6 validates it and explains each rule's result.

## Solutions
''', code=[
    C("Solutions 1 and 2: parity and initials", r'''
for n in 1...6 {
    print("\(n) is \(n % 2 == 0 ? "even" : "odd")")
}

let fullName = "Grace Brewster Hopper"
var initials = ""
for part in fullName.split(separator: " ") {
    if let letter = part.first {
        initials += String(letter)
    }
}
print(initials)
''', r'''
1 is odd
2 is even
3 is odd
4 is even
5 is odd
6 is even
GBH
''', r'''
- The ternary operator is used directly inside the interpolation; string literals inside `\( )` are allowed.
- `split(separator: " ")` gives the three names; `part.first` is the first character of each.
'''),
    C("Solutions 3 and 4: palindrome and vowels", r'''
let phrase = "Never odd or even"
let letters = phrase.lowercased().filter { $0 != " " }
print(letters == String(letters.reversed()))

let sentence = "Programming in Swift"
var vowels = 0
for ch in sentence.lowercased() {
    if "aeiou".contains(ch) {
        vowels += 1
    }
}
print("vowels:", vowels)
''', r'''
true
vowels: 5
''', r'''
- `filter { $0 != " " }` keeps every character except spaces, giving `neveroddoreven`, which reads the same backwards.
- `"aeiou".contains(ch)` checks whether the character is one of the vowels: o, a, i (programming), i (in), i (swift) = 5.
'''),
    C("Solution 5: Caesar cipher", r'''
let message = "hello swift"
var encoded = ""
for ch in message {
    if let value = ch.asciiValue, ch.isLowercase {
        let shifted = (value - 97 + 3) % 26 + 97
        encoded += String(Character(UnicodeScalar(shifted)))
    } else {
        encoded += String(ch)
    }
}
print(encoded)
''', r'''
khoor vzliw
''', r'''
- `ch.asciiValue` is the byte value of an ASCII character (97 for `a`); the `if let ..., ch.isLowercase` condition requires both.
- `value - 97` gives 0-25, adding 3 and taking `% 26` wraps around, adding 97 converts back to a letter code.
- `UnicodeScalar(shifted)` turns the `UInt8` into a scalar and `Character(...)` into a character. The space is copied unchanged.
'''),
    C("Solution 6: validating a username", r'''
import Foundation

let input = "  Ada_Lovelace99 "
let username = input.trimmingCharacters(in: .whitespaces)
let lengthOK = username.count >= 3 && username.count <= 15
var charactersOK = true
for ch in username {
    if !(ch.isASCII && (ch.isLetter || ch.isNumber || ch == "_")) {
        charactersOK = false
    }
}
let startsWithLetter = username.first?.isLetter ?? false
print("username: \(username)")
print("length 3-15: \(lengthOK) (\(username.count))")
print("allowed characters: \(charactersOK)")
print("starts with a letter: \(startsWithLetter)")
print(lengthOK && charactersOK && startsWithLetter ? "valid" : "invalid")
''', r'''
username: Ada_Lovelace99
length 3-15: true (14)
allowed characters: true
starts with a letter: true
valid
''', r'''
- Trimming removes the spaces; `Ada_Lovelace99` has 14 characters.
- The loop sets `charactersOK` to false if any character is not an ASCII letter, digit or underscore.
- `username.first?.isLetter ?? false` uses optional chaining and a default (module 4) because an empty string has no first character.
'''),
])

QZ = L("Quiz: Operators and Strings", 20, r'''
## Learning objectives

- Check your understanding of operators, precedence, ranges and string handling.
''', quiz=[
    Q("output", "What does this print?", "`11 3`", "`*` binds before `+` (1 + 10 = 11); `11 % 4` is 3.", code="let r = 1 + 2 * 5\nprint(r, r % 4)"),
    Q("mcq", "How do you increase `count` by one in Swift?", 2, "Swift has no `++`; compound assignment is the idiom.",
      options=["count++", "++count", "count += 1", "count =+ 1"]),
    Q("truefalse", "`0..<3` contains the value 3.", False, "A half-open range excludes its upper bound: 0, 1, 2."),
    Q("output", "What does this print?", "`5 6`", "`count` counts characters (é is one); `utf8.count` counts bytes (é is two).",
      code='let s = "résumé"\nprint(s.count - 1, s.utf8.count - 2)'),
    Q("debug", "Why does this not compile?", "Strings cannot be subscripted with an `Int`. Use `word.first` or `word[word.startIndex]`.",
      "String positions are `String.Index` values because characters have variable size.", code='let word = "Swift"\nprint(word[0])'),
    Q("multi", "Which expressions evaluate to `true`?", [0, 2],
      "A: string comparison by characters. B: `&&` needs both true. C: `||` needs one. D: `2...4` has three elements.",
      options=['"apple" < "banana"', "true && false", "false || 3 > 2", "(2...4).count == 2"]),
    Q("fill", "`\"a,,b\".split(separator: \",\").count` is ____.", "`2`", "By default `split` drops empty pieces."),
    Q("short", "Why does Swift return a `Substring` when you slice a `String`?", "A substring shares storage with the original string, so slicing is fast and does not copy. Convert it to `String` before keeping it long-term so the original can be released.",
      "This is a performance design; `String(substring)` makes an independent copy."),
    Q("mcq", "Which call requires `import Foundation`?", 3, "`replacingOccurrences(of:with:)` is a Foundation method; the others are in the standard library.",
      options=["uppercased()", "split(separator:)", "hasPrefix(_:)", "replacingOccurrences(of:with:)"]),
    Q("output", "What does this print?", "`odd`", "`7 % 2 == 0` is false, so the ternary yields the second value.", code='print(7 % 2 == 0 ? "even" : "odd")'),
])

AS = L("Assignment: Password Strength Checker", 60, r'''
## Learning objectives

- Process each character of user input and combine conditions into a score.
''', assignment={
    "title": "Password strength checker",
    "brief": "Read passwords from standard input, one per line, until the input ends. For each password print it masked with `*`, its length, a score out of 6 and a rating. Never print the password itself.",
    "requirements": [
        "Loop with `while let password = readLine()` until there is no more input.",
        "Score one point each for: length at least 8, length at least 12, an uppercase letter, a lowercase letter, a digit, a symbol (any other non-whitespace character).",
        "Rating: score 0-2 `weak`, 3-4 `medium`, 5-6 `strong`.",
        "Print exactly: `<stars> (<n> chars): score <s>/6, <rating>`.",
        "Classify characters with `Character` properties, not with hard-coded lists of letters.",
    ],
    "rubric": [("Reads every line until end of input", 15), ("Correct character classification", 25), ("Correct score", 25),
               ("Correct rating and masked output format", 20), ("No warnings, clear names", 15)],
    "hints": ["`isUppercase`, `isLowercase`, `isNumber`, `isWhitespace` on `Character`.", "`String(repeating: \"*\", count: password.count)` masks the password.",
              "`while let` is like `if let`, but repeats (module 5 covers loops)."],
    "solution": C("Password strength checker", r'''
while let password = readLine() {
    var hasUpper = false
    var hasLower = false
    var hasDigit = false
    var hasSymbol = false
    for ch in password {
        if ch.isUppercase {
            hasUpper = true
        } else if ch.isLowercase {
            hasLower = true
        } else if ch.isNumber {
            hasDigit = true
        } else if !ch.isWhitespace {
            hasSymbol = true
        }
    }
    var score = 0
    if password.count >= 8 { score += 1 }
    if password.count >= 12 { score += 1 }
    if hasUpper { score += 1 }
    if hasLower { score += 1 }
    if hasDigit { score += 1 }
    if hasSymbol { score += 1 }
    let rating = score <= 2 ? "weak" : (score <= 4 ? "medium" : "strong")
    let masked = String(repeating: "*", count: password.count)
    print("\(masked) (\(password.count) chars): score \(score)/6, \(rating)")
}
''', r'''
*** (3 chars): score 1/6, weak
********* (9 chars): score 4/6, medium
************** (14 chars): score 6/6, strong
''', r'''
- `abc`: only lowercase letters, score 1, weak.
- `Password1`: 9 characters (length >= 8), uppercase, lowercase, digit: score 4, medium.
- `Tr0ub4dor&3xyz`: 14 characters (both length points), uppercase `T`, lowercase, digits, symbol `&`: score 6, strong.
- The nested ternary is acceptable here because it has only two levels; with more ratings a `switch` (module 5) is clearer.
''', stdin="abc\nPassword1\nTr0ub4dor&3xyz\n"),
})

MODULE = M("Operators and Strings", "Arithmetic, comparison, logical and range operators, precedence, and working with strings, characters and Unicode.", [
    S("Concepts", "Operators and text.", [L1, L2, L3]),
    S("Practice", "Graded exercises on operators and strings.", [P]),
    S("Assessment", "Quiz and assignment.", [QZ, AS]),
])
