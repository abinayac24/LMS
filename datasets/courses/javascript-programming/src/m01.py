from h import C, L, Q, S, M, links

L1 = L("Course Overview and What JavaScript Is", 25, r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what JavaScript is and where it runs,
- explain the difference between the language (ECMAScript), the browser and Node.js,
- describe how this course is organised and how you will be assessed,
- list the prerequisites and the software you need.

## Welcome

JavaScript is the programming language of the web. Every modern browser contains a JavaScript engine, and since
2009 the same language also runs outside the browser through **Node.js**, on servers, laptops, build tools,
command-line programs and even embedded devices. If you learn JavaScript well you can write the interactive part
of a web page, the server that page talks to, the tests that check both, and the scripts that automate your daily
work.

This course takes you from your very first line of JavaScript to a complete, tested, multi-part project. It is
practical: almost every idea is shown in a complete program that you can run, with the exact output it prints.

## A short history

| Year | Event |
|---|---|
| 1995 | Brendan Eich creates the first version at Netscape in about ten days. |
| 1997 | The language is standardised as **ECMAScript** (ECMA-262). |
| 2009 | ES5 adds strict mode and JSON; Ryan Dahl releases **Node.js**. |
| 2015 | ES2015 ("ES6"): `let`/`const`, arrow functions, classes, modules, promises. |
| 2016 onwards | A new edition every year (async/await in 2017, optional chaining in 2020, ...). |

When people say "ES6+" or "modern JavaScript" they mean the language as it is since 2015. This course teaches
modern JavaScript from the start and only mentions older forms (such as `var`) so that you can read existing code.

## The language and its hosts

It helps to separate three things:

1. **The language** (ECMAScript): values, variables, operators, functions, objects, classes, promises. It is the
   same everywhere.
2. **The host environment**: the program that runs your code and gives it extra abilities.
   - A **browser** adds the DOM (`document`), events, `localStorage`, `fetch`, `alert` and so on.
   - **Node.js** adds files (`node:fs`), networking (`node:http`), processes, and a module system for packages.
3. **The engine** inside the host that compiles and executes the code (V8 in Chrome, Edge and Node.js;
   SpiderMonkey in Firefox; JavaScriptCore in Safari).

Code that only uses the language runs in both hosts. Code that uses `document` only runs in a browser, and code
that uses `require("node:fs")` only runs in Node.js. You will meet both, and each example in this course says
where it runs.

## What JavaScript is like

- **Dynamically typed**: a variable can hold a number now and a string later. Types belong to values, not to
  variables.
- **Interpreted and JIT-compiled**: you do not run a separate compiler; the engine compiles while it runs.
- **Multi-paradigm**: you can write procedural code, object-oriented code (with prototypes and classes) and
  functional code (functions are values).
- **Single-threaded with an event loop**: one piece of your code runs at a time; waiting (for a timer, a file, a
  network reply) is handled with callbacks, promises and `async`/`await`, so the program never freezes while it
  waits.

## How the course is organised

| Stage | Modules |
|---|---|
| Beginner | 1 Getting started, 2 Variables and types, 3 Control flow, 4 Functions, 5 Arrays, 6 Objects and JSON |
| Intermediate | 7 Strings and regular expressions, 8 Modern syntax and modules, 9 Closures, `this` and prototypes, 10 Classes |
| Advanced | 11 Errors and debugging, 12 Asynchronous JavaScript |
| Practical | 13 The browser (DOM, events, storage), 14 Node.js basics, 15 HTTP, REST and fetch, 16 Testing |
| Industry readiness | 17 Capstone project, 18 Final assessment |

Every module has three sections:

1. **Concepts**: two to four lessons with explanations and runnable examples.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world scenario,
   with solutions.
3. **Assessment**: a quiz with an answer key and an assignment with a rubric (100 points) and a reference solution.

## Prerequisites

- You can use a computer, install software and work with files and folders.
- You are comfortable typing commands in a terminal (we show every command).
- Basic HTML helps for module 13, but the module explains what it uses.
- No previous programming experience is required. School-level arithmetic is enough.

## What you need

- **Node.js** (the LTS version, 22 or newer) to run examples on your computer.
- A code editor; we use **Visual Studio Code**, which is free.
- A modern browser (Chrome, Edge, Firefox or Safari) with its developer tools.

The next lesson installs all three on Windows, macOS and Linux.

## How to study

1. Read the explanation.
2. Type the example yourself instead of copying it. Typing builds memory and you will make (and fix) small
   mistakes, which is how you learn the error messages.
3. Run it and compare your output with the expected output.
4. Change something and predict what will happen before you run it again.
5. Do the practice lesson before the quiz.

## Common mistakes

- **Confusing Java and JavaScript.** They are unrelated languages that share part of a name for historical
  marketing reasons.
- **Expecting browser features in Node.js** (`document`, `window`, `alert`) or Node features in the browser
  (`require("node:fs")`). Ask "which host am I in?" whenever something is "not defined".
- **Learning from very old tutorials** that use `var` everywhere and callbacks for everything. They still work, but
  modern code reads differently.

## Key points

- ECMAScript is the language; browsers and Node.js are hosts that add APIs.
- Modern JavaScript (ES2015 and later) is what this course teaches.
- Each module: concepts, practice, assessment.
""", links=links("intro", "js", "ecma", "fcc_full"))

L2 = L("Installing Node.js, VS Code and Browser DevTools", 35, r"""
## Learning objectives

By the end of this lesson you will be able to:

- install Node.js LTS from the official site on Windows, macOS or Linux,
- install Visual Studio Code and open a project folder,
- check the installation from a terminal,
- open the developer tools console in your browser and run JavaScript there.

## 1. Install Node.js

Always download Node.js from the official site **nodejs.org** (link in the resources). Choose the **LTS**
("long-term support") version; this course is tested with Node.js 22.

### Windows

1. Open the download page and pick the Windows Installer (`.msi`) for your processor (x64 for most PCs, ARM64 for
   ARM laptops).
2. Run it and accept the defaults. Keep "Add to PATH" selected.
3. Close every open terminal and open a new **PowerShell** or **Command Prompt** window (the new `PATH` is only read
   by new windows).

### macOS

1. Download the macOS Installer (`.pkg`) from the same page and run it.
2. Open **Terminal** (Applications > Utilities).

### Linux

The download page lists official options for Linux (prebuilt binaries, and instructions that use a version manager
such as `nvm` or `fnm`). Distribution packages (`apt install nodejs`) are often several versions behind; if you use
them, check the version first.

### Check the installation

In a new terminal type:

```text
node --version
npm --version
```

You should see something like `v22.x.x` and a version of npm (the package manager that ships with Node.js). If you
see "command not found" or "is not recognized", the terminal was opened before the installation, or `PATH` was not
updated: open a new terminal, and on Windows reboot if needed.

## 2. The Node.js REPL

Type `node` without arguments to start the **REPL** (Read-Eval-Print Loop). It evaluates each line you type:

```text
> 2 + 3
5
> "Java" + "Script"
'JavaScript'
> .exit
```

The REPL is great for trying a single expression. For anything longer, write a file.

## 3. Install Visual Studio Code

1. Download VS Code from **code.visualstudio.com** for your system and install it. On Windows tick
   "Add to PATH" and "Open with Code".
2. Create a folder for the course, for example `js-course`.
3. In VS Code choose **File > Open Folder...** and open it.
4. Open the integrated terminal with **View > Terminal** (shortcut: Ctrl+` on Windows/Linux, Cmd+` on macOS). The
   terminal starts in your project folder, so `node file.js` finds your files.

VS Code understands JavaScript out of the box: syntax colours, auto-completion, error underlines and a debugger. You
do not need any extension for this course. Formatter and linter extensions (Prettier, ESLint) are optional and are
discussed in module 16.

## 4. Browser developer tools

Every modern browser contains a JavaScript console.

| Browser | Open the console |
|---|---|
| Chrome / Edge | F12 or Ctrl+Shift+J (Windows/Linux), Cmd+Option+J (macOS) |
| Firefox | F12 or Ctrl+Shift+K (Windows/Linux), Cmd+Option+K (macOS) |
| Safari | Enable "Show features for web developers" in Settings > Advanced, then Cmd+Option+C |

Type `1 + 1` and press Enter: the console prints `2`. Type `document.title` and it prints the title of the page
you are on: the console runs in the page, with the DOM available. The **Sources** (Chrome/Edge) or **Debugger**
(Firefox) panel is where you will later set breakpoints, and **Application > Local Storage** shows stored data
(module 13).

## 5. A safe working setup

- Keep one folder per module, e.g. `js-course/m01`.
- Name files in lower case without spaces: `hello.js`, `grade-calculator.js`.
- Save before you run (VS Code shows a dot on unsaved tabs). Turning on **File > Auto Save** avoids most
  "my change did nothing" moments.

## Example: checking your environment

The program below prints facts about the Node.js process that runs it. Save it as `main.js` and run `node main.js`.
Your version numbers may differ from the ones in the lesson; the program below only prints things that are the same
everywhere.

## Common mistakes

- **Running `node main.js` in the wrong folder.** The error is `Cannot find module '.../main.js'`. Use `cd` to go to
  the folder, or use VS Code's integrated terminal.
- **Typing JavaScript into the shell instead of the REPL.** `console.log("hi")` typed into PowerShell is not
  JavaScript. Start `node` first, or put the code in a file.
- **Installing an old Node.js from a random website.** Use nodejs.org only.
- **Forgetting to reopen the terminal after installing**, so `node` is "not recognized".
""", code=[
    C("Environment check", r"""
const major = Number(process.versions.node.split(".")[0]);
console.log("Node.js is installed:", typeof process.versions.node === "string");
console.log("Major version at least 18:", major >= 18);
console.log("typeof document:", typeof document);
console.log("typeof require:", typeof require);
""", r"""
Node.js is installed: true
Major version at least 18: true
typeof document: undefined
typeof require: function
""", r"""
- `process.versions.node` is a string such as `"22.11.0"`; `split(".")[0]` takes the part before the first dot and
  `Number(...)` turns it into a number.
- `console.log` prints its arguments separated by a space.
- `typeof document` is `"undefined"`: there is no DOM in Node.js. In a browser console the same line prints
  `"object"`.
- `typeof require` is `"function"`: CommonJS `require` exists in Node.js scripts but not in a browser.
"""),
], links=links("nodedl", "vscode", "vscodenode", "console", "nodeintro"))

L3 = L("Your First Program and Running the Course Examples", 30, r"""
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
""", code=[
    C("Hello world with values", r"""
console.log("Hello, world!");
console.log("The answer is", 42);
console.log("2 + 3 =", 2 + 3);
console.log("Hello" + ", " + "JavaScript");
""", r"""
Hello, world!
The answer is 42
2 + 3 = 5
Hello, JavaScript
""", r"""
- Line 1 prints one string.
- Line 2 passes two values; `console.log` inserts one space between them.
- Line 3 evaluates `2 + 3` before printing.
- Line 4 uses `+` on strings, which joins (concatenates) them.
"""),
    C("A small receipt with template literals", r"""
const item = "Notebook";
const price = 3.5;
const quantity = 4;
const total = price * quantity;

console.log(`Item: ${item}`);
console.log(`Quantity: ${quantity}`);
console.log(`Total: ${total.toFixed(2)}`);
console.log(`Paid in full: ${total <= 20}`);
""", r"""
Item: Notebook
Quantity: 4
Total: 14.00
Paid in full: true
""", r"""
- `const` creates a named value that will not be reassigned (module 2 covers it in detail).
- `${item}` inserts the value of `item` into the string.
- `total.toFixed(2)` formats the number with exactly two decimals and returns a string: `"14.00"`.
- `${total <= 20}` evaluates a comparison and inserts `true`.
"""),
    C("Seeing a runtime error", r"""
console.log("Before the error");
console.lgo("This line has a typo");
console.log("Never printed");
""", r"""
Before the error
TypeError: console.lgo is not a function
""", r"""
- The first line runs and prints normally.
- On line 2 `console.lgo` is `undefined`, and calling `undefined` throws a `TypeError`. Node.js prints the stack
  trace and exits with a non-zero status, so line 3 never runs.
- The expected output above shows only the two lines that matter; your terminal also shows the code excerpt and the
  `at ...` lines with your own file path.
""", expect_fail=True, check="lines"),
], links=links("grammar", "traversy_crash"))

PRACTICE = L("Practice: First Programs", 40, r"""
## Learning objectives

- practise writing, running and fixing small Node.js programs,
- use `console.log` and template literals confidently,
- read error messages and locate the problem.

## How to use this practice lesson

Each exercise has a level. Write your own solution in a new file before reading the solution. Solutions that are
complete programs are given as runnable examples below with their exact output.

## Exercise 1 (beginner): Business card

Print a four-line "business card" with your name, role, city and e-mail, each line starting with a label. Use one
`const` per value and template literals.

## Exercise 2 (beginner): Arithmetic table

Store two numbers `a = 17` and `b = 5` and print their sum, difference, product, quotient (two decimals) and
remainder, one per line, in the form `17 + 5 = 22`.

## Exercise 3 (intermediate): Unit converter

A recipe needs 250 grams of flour and 0.4 litres of milk. Print both amounts in ounces (1 g = 0.035274 oz) and in
US cups (1 l = 4.22675 cups), rounded to one decimal.

## Exercise 4 (debugging)

This program should print `Welcome, Asha! You have 3 new messages.` but it fails. Find every problem before you look
at the explanation.

```js
const name = "Asha"
const count = 3;
Console.log("Welcome, ${name}! You have " + count + " new messages.');
```

Problems:

1. `Console` must be `console` (`ReferenceError: Console is not defined`).
2. The string starts with `"` and ends with `'`: a `SyntaxError`.
3. `${name}` inside double quotes is not replaced. Use a template literal for the whole message.

The first line's missing semicolon is not an error (automatic semicolon insertion adds it) but add it for
consistency.

## Exercise 5 (advanced): Real-world scenario, a till slip

A cafe sells 2 coffees at 2.80, 1 sandwich at 5.45 and 3 cookies at 1.20. Print a till slip with one line per item
(name, quantity, line total with two decimals), a subtotal, 8% tax and the total, aligned with `padEnd` and
`padStart` (a string method that pads to a width; see the solution).
""", code=[
    C("Solution 2: arithmetic table", r"""
const a = 17;
const b = 5;
console.log(`${a} + ${b} = ${a + b}`);
console.log(`${a} - ${b} = ${a - b}`);
console.log(`${a} * ${b} = ${a * b}`);
console.log(`${a} / ${b} = ${(a / b).toFixed(2)}`);
console.log(`${a} % ${b} = ${a % b}`);
""", r"""
17 + 5 = 22
17 - 5 = 12
17 * 5 = 85
17 / 5 = 3.40
17 % 5 = 2
""", r"""
- `%` is the remainder operator: 17 = 3 * 5 + 2.
- The quotient is wrapped in parentheses before `.toFixed(2)` so the method applies to the result.
"""),
    C("Solution 3: unit converter", r"""
const flourGrams = 250;
const milkLitres = 0.4;
const OZ_PER_GRAM = 0.035274;
const CUPS_PER_LITRE = 4.22675;

console.log(`Flour: ${flourGrams} g = ${(flourGrams * OZ_PER_GRAM).toFixed(1)} oz`);
console.log(`Milk: ${milkLitres} l = ${(milkLitres * CUPS_PER_LITRE).toFixed(1)} cups`);
""", r"""
Flour: 250 g = 8.8 oz
Milk: 0.4 l = 1.7 cups
""", r"""
- Constants in UPPER_CASE name fixed conversion factors, a common convention.
- 250 * 0.035274 = 8.8185, shown as `8.8`; 0.4 * 4.22675 = 1.6907, shown as `1.7`.
"""),
    C("Solution 4: fixed welcome message", r"""
const name = "Asha";
const count = 3;
console.log(`Welcome, ${name}! You have ${count} new messages.`);
""", r"""
Welcome, Asha! You have 3 new messages.
""", r"""
- One template literal replaces the mix of quote styles and `+` operators.
"""),
    C("Solution 5: till slip", r"""
const tax = 0.08;
const coffee = 2 * 2.8;
const sandwich = 1 * 5.45;
const cookies = 3 * 1.2;
const subtotal = coffee + sandwich + cookies;
const taxAmount = subtotal * tax;

console.log("Coffee".padEnd(10) + "x2".padStart(4) + coffee.toFixed(2).padStart(8));
console.log("Sandwich".padEnd(10) + "x1".padStart(4) + sandwich.toFixed(2).padStart(8));
console.log("Cookie".padEnd(10) + "x3".padStart(4) + cookies.toFixed(2).padStart(8));
console.log("-".repeat(22));
console.log("Subtotal".padEnd(14) + subtotal.toFixed(2).padStart(8));
console.log("Tax 8%".padEnd(14) + taxAmount.toFixed(2).padStart(8));
console.log("Total".padEnd(14) + (subtotal + taxAmount).toFixed(2).padStart(8));
""", r"""
Coffee      x2    5.60
Sandwich    x1    5.45
Cookie      x3    3.60
----------------------
Subtotal         14.65
Tax 8%            1.17
Total            15.82
""", r"""
- `padEnd(10)` adds spaces after a string until it is 10 characters long; `padStart(8)` adds them in front, which
  right-aligns numbers.
- `"-".repeat(22)` builds a separator line.
- Money is calculated with floating-point numbers here; `toFixed(2)` rounds for display. Module 2 explains why
  values such as `0.1 + 0.2` are not exact and how real billing code avoids it (working in cents).
"""),
])

QUIZ = L("Quiz: Getting Started", 20, r"""
## Learning objectives

- check your understanding of hosts, tools and your first programs.

Answer every question, then compare with the answer key at the end.
""", quiz=[
    Q("mcq", "Which program runs JavaScript files from a terminal?",
      1, "Node.js is the host that runs `.js` files outside a browser with `node file.js`.",
      options=["npm", "node", "code", "javac"]),
    Q("truefalse", "`document` is available in a Node.js script without any extra package.",
      False, "The DOM is a browser API. In Node.js `typeof document` is `\"undefined\"`."),
    Q("output", "What does this program print?", "`3 + 4 = 7`",
      "Inside a template literal `${a + b}` evaluates the expression: 7.",
      code=r"""
const a = 3;
const b = 4;
console.log(`${a} + ${b} = ${a + b}`);
"""),
    Q("multi", "Which of these are JavaScript hosts?", [0, 2],
      "Browsers and Node.js are host environments. V8 is an engine used inside hosts; ECMAScript is the standard.",
      options=["A web browser", "ECMAScript", "Node.js", "The V8 engine"]),
    Q("fill", "The standardised name of the JavaScript language is ______.", "ECMAScript",
      "ECMA-262 defines ECMAScript; JavaScript is its best-known implementation."),
    Q("debug", "Why does this line fail, and how do you fix it?", "Wrong capitalisation: `Console` is not defined. Use `console.log(\"Hi\");`.",
      "JavaScript is case-sensitive; the global object is `console`.", code=r"""
Console.log("Hi");
"""),
    Q("short", "You installed Node.js but `node --version` says \"not recognized\". Give the most likely cause and fix.",
      "The terminal was opened before installation, so it has the old PATH. Close it and open a new terminal (reboot on Windows if needed).",
      "Environment variables such as PATH are read when a terminal starts."),
    Q("mcq", "What does `console.log(\"a\", 1, true)` print?", 2,
      "Multiple arguments are printed separated by single spaces.",
      options=["a1true", "a,1,true", "a 1 true", "\"a\" 1 true"]),
    Q("truefalse", "ES2015 (often called ES6) introduced `let`, `const`, arrow functions and classes.", True,
      "These are the headline features of the 2015 edition."),
])

ASSIGN = L("Assignment: Personal Profile Printer", 45, r"""
## Learning objectives

- combine constants, arithmetic and template literals in a complete program,
- use string padding and repetition helpers (`padEnd`, `repeat`) for aligned output,
- produce neatly aligned console output that matches a specification character-for-character.

## Before you begin

Read the requirements and sample output carefully before writing `profile.js`. Store fixed configuration values such as `CURRENT_YEAR` and `COURSE_WEEKS` in uppercase `const` identifiers so there are no magic numbers buried in calculations. Pay close attention to label padding widths (`12` characters) and colons so every row aligns cleanly underneath the top border, and run the script with `node profile.js` to verify your output line by line before moving to Module 2.
""", assignment={
    "title": "Personal profile printer",
    "brief": "Write `profile.js` that prints a formatted profile card for a learner, including two calculated values.",
    "requirements": [
        "Store name, city, birth year and weekly study hours in `const` variables.",
        "Use a constant `CURRENT_YEAR = 2026` and calculate the age the learner reaches this year.",
        "Calculate the total study hours for a 12-week course.",
        "Print a box: a top border, one line per field with labels padded to the same width, and a bottom border.",
        "Use template literals for every printed line that contains a value.",
    ],
    "rubric": [("Program runs without errors", 20), ("Correct calculations (age and hours)", 25),
               ("Uses const and template literals as required", 20), ("Aligned, readable output", 25),
               ("Meaningful names and comments", 10)],
    "hints": ["`\"Name\".padEnd(12)` pads a label to 12 characters.", "`\"=\".repeat(30)` makes a border."],
    "solution": C("Profile printer reference solution", r"""
// Profile printer: shows a learner's details and two derived values.
const CURRENT_YEAR = 2026;
const COURSE_WEEKS = 12;

const name = "Ravi Kumar";
const city = "Chennai";
const birthYear = 2004;
const hoursPerWeek = 6;

const age = CURRENT_YEAR - birthYear;
const totalHours = hoursPerWeek * COURSE_WEEKS;
const border = "=".repeat(30);

console.log(border);
console.log(`${"Name".padEnd(12)}: ${name}`);
console.log(`${"City".padEnd(12)}: ${city}`);
console.log(`${"Age in 2026".padEnd(12)}: ${age}`);
console.log(`${"Hours/week".padEnd(12)}: ${hoursPerWeek}`);
console.log(`${"Course hours".padEnd(12)}: ${totalHours}`);
console.log(border);
""", r"""
==============================
Name        : Ravi Kumar
City        : Chennai
Age in 2026 : 22
Hours/week  : 6
Course hours: 72
==============================
""", r"""
- Fixed facts (`CURRENT_YEAR`, `COURSE_WEEKS`) are named constants, so the calculation lines read like sentences.
- Every label is padded to 12 characters, so the colons line up.
"""),
})

MODULE = M("Getting Started with JavaScript", "What JavaScript is, installing Node.js, VS Code and browser tools, and writing and running your first programs.", [
    S("Concepts", "The language, its hosts, the toolchain and the first program.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
