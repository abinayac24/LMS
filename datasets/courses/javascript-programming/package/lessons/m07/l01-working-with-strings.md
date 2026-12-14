## Learning objectives

By the end of this lesson you will be able to:

- use template literals, escape sequences and multi-line strings,
- access characters and search inside strings,
- transform strings with the most important methods,
- explain string immutability and Unicode pitfalls.

## Creating strings

```js
const a = 'single';
const b = "double";
const c = `template with ${a} and
a line break`;
```

Escape sequences inside quotes: `\n` new line, `\t` tab, `\\` backslash, `\"` and `\'` quotes, `\u00e9` a Unicode
character. Template literals keep real line breaks and only need `` \` `` and `\${` escaped.

## Characters and length

- `s.length` is the number of UTF-16 code units (usually the number of characters).
- `s[0]` or `s.at(-1)` reads a character; out of range gives `undefined`.
- Strings are **immutable**: `s[0] = "X"` does nothing. Every method returns a new string.

Some characters (most emoji, some rare scripts) use two code units, so `"😀".length` is 2. `[...s]` and `for...of`
split by code points, which is safer for such text.

## Searching

| Method | Returns |
|---|---|
| `includes(sub)` | boolean |
| `startsWith(sub)`, `endsWith(sub)` | boolean |
| `indexOf(sub)`, `lastIndexOf(sub)` | position or -1 |
| `search(regex)` | position of first regex match or -1 |

All searches are case-sensitive; compare lower-cased copies for case-insensitive checks.

## Transforming

| Method | Example | Result |
|---|---|---|
| `toUpperCase()`, `toLowerCase()` | `"Hi".toUpperCase()` | `"HI"` |
| `trim()`, `trimStart()`, `trimEnd()` | `"  x ".trim()` | `"x"` |
| `slice(start, end)` | `"JavaScript".slice(0, 4)` | `"Java"` |
| `slice(-n)` | `"JavaScript".slice(-6)` | `"Script"` |
| `replace(a, b)`, `replaceAll(a, b)` | `"a-b-c".replaceAll("-", "+")` | `"a+b+c"` |
| `split(sep)` | `"a,b".split(",")` | `["a", "b"]` |
| `padStart(n, ch)`, `padEnd(n, ch)` | `"7".padStart(3, "0")` | `"007"` |
| `repeat(n)` | `"ab".repeat(3)` | `"ababab"` |

`array.join(sep)` is the reverse of `split`. `replace` with a string replaces only the first occurrence.

## Comparing strings

`===` compares exactly. `<`/`>` compare code units (upper-case before lower-case). For human ordering use
`a.localeCompare(b)`. For case-insensitive equality compare `a.toLowerCase() === b.toLowerCase()`.

## Building strings efficiently

Template literals for formatting; for many pieces, collect them in an array and `join` once. Modern engines make
`+=` in a loop fast enough for normal sizes, so choose what reads best.

## Common mistakes

- **Expecting a method to change the string in place**: `name.trim();` alone does nothing; assign the result.
- **Using `replace` to replace all occurrences**: use `replaceAll` or a regex with the `g` flag.
- **Case-sensitive comparisons of user input.**
- **Confusing `slice(start, end)` with a length**: the second argument is an end index (excluded).

#### Example: Searching and transforming strings

```js
const title = "  JavaScript: The Good Parts  ";
const clean = title.trim();
console.log(`[${clean}]`, clean.length);
console.log(clean.toUpperCase(), clean.toLowerCase());
console.log(clean.includes("Good"), clean.includes("good"), clean.startsWith("Java"), clean.endsWith("Parts"));
console.log(clean.indexOf("a"), clean.lastIndexOf("a"), clean.indexOf("z"));
console.log(clean.slice(0, 10), "|", clean.slice(-5), "|", clean.at(-1));
console.log("a-b-c".replace("-", "+"), "a-b-c".replaceAll("-", "+"));
console.log("red,green,,blue".split(","), "abc".split(""));
console.log("7".padStart(3, "0"), "ab".repeat(3), ["x", "y"].join("/"));
title.trim();
console.log(title.length);
```

Expected output:

```text
[JavaScript: The Good Parts] 26
JAVASCRIPT: THE GOOD PARTS javascript: the good parts
true false true true
1 22 -1
JavaScript | Parts | s
a+b-c a+b+c
[ 'red', 'green', '', 'blue' ] [ 'a', 'b', 'c' ]
007 ababab x/y
30
```

- `trim` returns a new string; `title` itself still has its spaces (length 30), as the last line shows.
- `includes` is case-sensitive.
- `slice(-5)` takes the last five characters.
- `replace` with a string changes only the first match; `replaceAll` changes every match.
- Splitting `",,"` yields an empty string between the commas.

#### Example: Escapes, multi-line text and Unicode

```js
const path = "C:\\Users\\dev";
const quote = 'She said "hi" and it\'s fine';
console.log(path);
console.log(quote);
console.log("Tab\tseparated\nnew line");
const report = `Name:\t${"Ana"}
Score:\t${9 * 10}`;
console.log(report);
console.log("caf\u00e9");
const smile = "hi 😀";
console.log(smile.length, [...smile].length);
console.log("apple" < "Banana", "apple".localeCompare("Banana", "en"));
const a = "Hello";
const b = "hello";
console.log(a === b, a.toLowerCase() === b.toLowerCase());
```

Expected output:

```text
C:\Users\dev
She said "hi" and it's fine
Tab	separated
new line
Name:	Ana
Score:	90
café
5 4
false -1
false true
```

- `\\` produces one backslash; `\'` allows an apostrophe inside single quotes.
- `\t` is a tab character and `\n` a new line.
- The emoji uses two UTF-16 code units, so `length` is 5 although `[...smile]` (code points) gives 4.
- `"a"` (97) is greater than `"B"` (66), so `<` gives false, while `localeCompare` puts "apple" first (-1).
