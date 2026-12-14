## Learning objectives

By the end of this lesson you will be able to:

- write, save and run a JavaScript program with Node.js,
- use `console.log` to print text and values,
- read a basic error message and fix it,
- download and run the example files that come with each module.

## Hello, world

Create a file `main.js` in your course folder with one line:

```js
console.log("Hello, world!");
```

Run it from the terminal in the same folder:

```text
node main.js
```

`console` is an object provided by the host; `log` is one of its methods; the text between the quotes is a
**string**. Each `console.log` call prints one line.

## Statements, semicolons and comments

A program is a list of **statements** executed from top to bottom. A statement usually ends with a semicolon.
JavaScript can insert most missing semicolons for you (automatic semicolon insertion), but this course always writes
them, because the rules have a few surprising edge cases.

```js
// a single-line comment
/* a comment
   over several lines */
console.log("one"); console.log("two"); // two statements on one line (legal, but avoid)
```

## Printing values

`console.log` accepts any number of values and prints them separated by single spaces. Numbers are printed as
numbers, strings without quotes, and calculations are evaluated first.

## Template literals

A string in backticks (`` ` ``) is a **template literal**. `${...}` inside it inserts the value of an expression.
They are the clearest way to build output and you will see them in almost every example.

## Reading an error

If you type `console.lgo("x")`, Node.js stops and prints a **stack trace**. The important lines are:

```text
console.lgo("x");
        ^
TypeError: console.lgo is not a function
    at Object.<anonymous> (/home/you/js-course/main.js:1:9)
```

- The first lines show the code and point at the problem.
- `TypeError: console.lgo is not a function` is the **error type and message**.
- `main.js:1:9` is the **file, line and column**.

Read the message, go to the line, fix, save, run again. That loop is most of programming.

## The course example files

Every module has a downloadable resource "Module N source code (all examples)". It is a plain text file that
contains every example of the module, each introduced by a header line such as:

```text
=== Hello world with values [m01-l03-c1]  ===
```

To run one example:

1. Copy the code under the header into a new file. Use the file name shown after the brackets when there is one
   (some examples use `main.mjs` or need a supporting file); otherwise call it `main.js`.
2. If the header is followed by "supporting file `name`", save that part under that name in the same folder.
3. Run `node main.js` (or the file name you used) and compare with the "Expected output" in the lesson.

Examples marked **browser-only** cannot run in Node.js; each one says how to open it in a browser.

## Common mistakes

- **Mismatched quotes**: `console.log("Hello');` gives `SyntaxError: Invalid or unexpected token`.
- **Wrong capitalisation**: `Console.log` fails with `ReferenceError: Console is not defined`. JavaScript is
  case-sensitive.
- **Using `${}` inside normal quotes**: `"Total: ${x}"` prints the characters literally. Use backticks.
- **Smart quotes** pasted from a word processor (“ ”) are not valid string delimiters.

#### Example: Hello world with values

```js
console.log("Hello, world!");
console.log("The answer is", 42);
console.log("2 + 3 =", 2 + 3);
console.log("Hello" + ", " + "JavaScript");
```

Expected output:

```text
Hello, world!
The answer is 42
2 + 3 = 5
Hello, JavaScript
```

- Line 1 prints one string.
- Line 2 passes two values; `console.log` inserts one space between them.
- Line 3 evaluates `2 + 3` before printing.
- Line 4 uses `+` on strings, which joins (concatenates) them.

#### Example: A small receipt with template literals

```js
const item = "Notebook";
const price = 3.5;
const quantity = 4;
const total = price * quantity;

console.log(`Item: ${item}`);
console.log(`Quantity: ${quantity}`);
console.log(`Total: ${total.toFixed(2)}`);
console.log(`Paid in full: ${total <= 20}`);
```

Expected output:

```text
Item: Notebook
Quantity: 4
Total: 14.00
Paid in full: true
```

- `const` creates a named value that will not be reassigned (module 2 covers it in detail).
- `${item}` inserts the value of `item` into the string.
- `total.toFixed(2)` formats the number with exactly two decimals and returns a string: `"14.00"`.
- `${total <= 20}` evaluates a comparison and inserts `true`.

#### Example: Seeing a runtime error

```js
console.log("Before the error");
console.lgo("This line has a typo");
console.log("Never printed");
```

Expected output:

```text
Before the error
TypeError: console.lgo is not a function
```

- The first line runs and prints normally.
- On line 2 `console.lgo` is `undefined`, and calling `undefined` throws a `TypeError`. Node.js prints the stack
  trace and exits with a non-zero status, so line 3 never runs.
- The expected output above shows only the two lines that matter; your terminal also shows the code excerpt and the
  `at ...` lines with your own file path.
