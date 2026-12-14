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
