MODULE = {
    "n": 1,
    "title": "Introduction to Python",
    "description": "Meet Python: what it is, what it is used for, how to install it and run "
    "programs, and the basic rules of Python syntax (statements, indentation, comments and "
    "print).",
    "concepts_description": "What Python is, how to set it up and run code, and the syntax "
    "rules every program follows.",
    "concepts": [
        {
            "slug": "what-is-python",
            "title": "What is Python?",
            "minutes": 12,
            "body": r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what Python is and what kind of language it is,
- name common things people build with Python,
- describe the difference between source code and the interpreter that runs it.

## A language for people first

Python is a general-purpose programming language created by Guido van Rossum and first released
in 1991. Its design goal is readable code: programs look close to plain English and use
indentation, not curly braces, to show structure. That makes Python a popular first language and
also a serious tool for professionals.

Python is **interpreted**. You write source code in a text file (usually ending in `.py`). A
program called the *interpreter* reads the file and carries out your instructions. You do not
have to compile it first.

Python is also **dynamically typed**: you do not declare what kind of value a name will hold,
because the value itself knows its type. You will see this in Module 2.

## What is Python used for?

| Area | Examples |
|------|----------|
| Automation and scripting | renaming files, sending reports, cleaning spreadsheets |
| Web development | back-end services and APIs |
| Data analysis and science | statistics, charts, machine learning |
| Education | teaching programming concepts |
| Testing and tooling | test scripts, build tools, command-line utilities |

Much of this power comes from the *standard library*, a large set of ready-made modules that
ships with Python, and from a huge community of third-party packages.

## Your first look at Python code

Here is a complete Python program:

```python
print("Hello, Python!")
```

Running it displays:

```text
Hello, Python!
```

`print` is a built-in *function*. The text in quotes is a *string*. The parentheses hold the
value we hand to the function.

## Python versions

Python 3 is the current major version and the one this course uses. Python 2 reached end of
life in 2020 and should not be used for new work. Examples in this course target Python 3.10
or newer.

## Summary

- Python is a readable, general-purpose, interpreted, dynamically typed language.
- It is used for scripting, web back-ends, data work, teaching and more.
- Source code lives in `.py` files and is run by the Python interpreter.
- This course uses Python 3.
''',
        },
        {
            "slug": "install-and-first-program",
            "title": "Installing Python and running your first program",
            "minutes": 20,
            "body": r'''
## Learning objectives

- check whether Python is installed and which version you have,
- use the interactive interpreter (the REPL),
- save and run a script file from the command line.

## Step 1: get Python

Download the installer for your operating system from the official website,
python.org, and run it. On Windows, tick **Add python.exe to PATH** on the first screen of the
installer so the commands below work in any terminal. On macOS and Linux, Python 3 is often
already present or available through your package manager.

## Step 2: check the installation

Open a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS or Linux) and run:

```text
python --version
```

You should see something like `Python 3.12.4`. On some macOS and Linux systems the command is
`python3 --version` and you run programs with `python3`. Use whichever works for you; the rest
of the course writes `python`.

## Step 3: the interactive interpreter

Typing `python` on its own starts the **REPL** (read, evaluate, print, loop). You see a prompt
that looks like `>>>`. Type an expression and press Enter; Python shows the result at once.

```text
>>> 2 + 3
5
>>> "py" * 3
'pypypy'
>>> exit()
```

The REPL is the best place to try small ideas. Nothing you type there is saved.

## Step 4: write and run a script

For anything longer than a few lines, save your code in a file. Create `hello.py` in any
folder with a plain text editor (or an editor such as VS Code or IDLE, which comes with Python):

```python
name = "Asha"
print("Hello,", name)
print("Welcome to Python Fundamentals.")
```

Open a terminal in that folder and run:

```text
python hello.py
```

Output:

```text
Hello, Asha
Welcome to Python Fundamentals.
```

Notice that `print("Hello,", name)` joined two values with a space. We explore `print` in the
next lesson.

## Common problems

| Message | Likely cause |
|---------|--------------|
| `'python' is not recognized` | Python is not on the PATH. Re-run the installer and tick the PATH option, or try `py` on Windows. |
| `can't open file ... No such file` | The terminal is in a different folder from the script. Use `cd` to move, or give the full path. |
| `SyntaxError` | A typo in the code, for example a missing quote or bracket. Read the line number in the message. |

## Summary

- `python --version` tells you which Python you have.
- `python` starts the REPL for quick experiments.
- `python file.py` runs a script.
- Read error messages from the bottom up: the last line names the problem, the line above it
  shows where.
''',
        },
        {
            "slug": "syntax-basics",
            "title": "Python syntax basics: statements, indentation and comments",
            "minutes": 20,
            "body": r'''
## Learning objectives

- write statements and understand how Python ends them,
- use indentation correctly,
- add comments and use `print` with its `sep` and `end` options.

## Statements

A Python program is a list of **statements**, run from top to bottom. Usually one statement sits
on one line and the line break ends it:

```python
greeting = "Good morning"
print(greeting)
```

You may put two statements on one line with a semicolon, but the convention is one per line.

## Indentation is part of the syntax

Many languages use braces to group code. Python uses **indentation**: lines that belong together
are indented by the same amount, normally four spaces. A line ending in a colon (`:`) opens a
block, and the next lines must be indented.

```python
temperature = 31
if temperature > 30:
    print("It is hot")
    print("Drink water")
print("Done")
```

Output:

```text
It is hot
Drink water
Done
```

The first two `print` calls belong to the `if` block. The last one is indented less, so it runs
no matter what. Mixing tabs and spaces, or indenting inconsistently, causes an
`IndentationError`. Configure your editor to insert four spaces when you press Tab.

## Comments

A comment is a note for humans. Python ignores everything from `#` to the end of the line.

```python
# Convert minutes to seconds
minutes = 5
seconds = minutes * 60  # 60 seconds in a minute
print(seconds)
```

Good comments explain *why* something is done, not what the code already says. Python has no
special multi-line comment, so use several lines that each start with `#`.

## Names are case sensitive

`score`, `Score` and `SCORE` are three different names. Keywords such as `if` and `for`, and
built-in functions such as `print`, also have exact spellings, so `Print("hi")` fails.

## More about print

`print` can take several values and writes them separated by a space, followed by a newline.
Two keyword options change that:

```python
print("2026", "12", "01", sep="-")
print("Loading", end="...")
print("done")
print("Tab\tseparated")
print("Line one\nLine two")
```

Output:

```text
2026-12-01
Loading...done
Tab	separated
Line one
Line two
```

- `sep` sets what goes between values.
- `end` sets what is written at the end (a newline by default).
- `\n` is a newline and `\t` is a tab inside a string.

## Long lines

Statements can continue inside brackets without any special character:

```python
total = (10 + 20 +
         30 + 40)
print(total)
```

Output:

```text
100
```

## Summary

- One statement per line; a colon opens an indented block.
- Indent with four spaces and be consistent.
- `#` starts a comment.
- `print(..., sep=..., end=...)` controls how output is joined and ended.
- Names are case sensitive.
''',
        },
    ],
    "exercises": {
        "minutes": 30,
        "body": r'''
Try each exercise on your own first, then compare with the solution. There is usually more than
one correct answer.

## Exercises

**1. Greeting.** Store your first name in a variable called `name` and print
`Hello, <name>! Welcome to Python.` using `print` with two arguments.

**2. Receipt.** Print these three lines using one `print` call per line: the word `Receipt`, a
line of ten dashes, and `Total: 250`.

**3. Dates.** Print the numbers 31, 12 and 2026 on one line separated by slashes, so that the
output is `31/12/2026`. Use the `sep` option.

**4. Same line.** Use two `print` calls to display `Python is fun` on a single line of output.
The first call must print `Python is` and the second `fun`.

**5. Fix the block.** This program should print `Positive` and then `Finished`, but it fails
with an error. Explain why and write the corrected version.

```text
number = 8
if number > 0:
print("Positive")
print("Finished")
```

**6. Comment it.** Add a comment above each line of the following program that explains why
the line is there, not just what it does:

```text
radius = 5
area = 3.14159 * radius * radius
print(area)
```

## Solutions

**1.**

```python
name = "Asha"
print("Hello,", name + "! Welcome to Python.")
```

`print("Hello,", name, ...)` would insert a space before the exclamation mark, so we join the
punctuation to the name with `+` (joining strings is covered in Module 2).

**2.**

```python
print("Receipt")
print("----------")
print("Total: 250")
```

**3.**

```python
print(31, 12, 2026, sep="/")
```

**4.**

```python
print("Python is", end=" ")
print("fun")
```

**5.** The line after `if number > 0:` is not indented, so Python raises an
`IndentationError: expected an indented block`. Indent the `print("Positive")` line by four
spaces:

```python
number = 8
if number > 0:
    print("Positive")
print("Finished")
```

**6.** One possible answer:

```python
# The circle's radius in centimetres
radius = 5
# Area formula: pi times radius squared, using 3.14159 as an approximation of pi
area = 3.14159 * radius * radius
# Show the result so the user can read it
print(area)
```

Output of the corrected program: `78.53975`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
Answer each question first, then check the answer key at the end.

## Multiple choice

**Q1.** Python is best described as:

- A. a compiled language that produces an `.exe` file only
- B. an interpreted, general-purpose language
- C. a markup language for web pages
- D. a database system

**Q2.** Which command displays the installed Python version?

- A. `python --version`
- B. `python --help-version`
- C. `version python`
- D. `python -install`

**Q3.** What does Python use to group the statements in a block?

- A. curly braces `{ }`
- B. the words `begin` and `end`
- C. indentation
- D. semicolons

**Q4.** What is the output of `print("a", "b", sep="-")`?

- A. `a b`
- B. `ab`
- C. `a-b`
- D. `a - b`

**Q5.** Which line is a valid comment?

- A. `// this is a note`
- B. `# this is a note`
- C. `<!-- this is a note -->`
- D. `** this is a note`

**Q6.** What does the `>>>` prompt tell you?

- A. a script has finished
- B. you are in the interactive interpreter
- C. an error occurred
- D. Python is not installed

## True or false

**Q7.** `Name` and `name` refer to the same variable in Python. (True / False)

**Q8.** Python 3 is the version used for new projects. (True / False)

## Short answer

**Q9.** Write one line of code that prints `Hi` without ending the output line (the next
`print` should continue on the same line).

**Q10.** In one sentence, explain what an `IndentationError` means.

## Answer key

1. **B.** Python is interpreted and general purpose.
2. **A.** `python --version` (or `python3 --version` on some systems).
3. **C.** Indentation, usually four spaces.
4. **C.** `sep` replaces the default space, giving `a-b`.
5. **B.** A comment starts with `#`.
6. **B.** `>>>` is the REPL prompt.
7. **False.** Names are case sensitive, so these are two different names.
8. **True.** Python 2 is no longer supported.
9. `print("Hi", end="")`. Any `end` value that is not a newline also works, for example
   `end=" "`.
10. It means a line is indented incorrectly: for example, a block after a colon is not indented,
    or the indentation is inconsistent.
''',
    },
    "cheatsheet": {
        "title": "Introduction to Python - quick reference",
        "blocks": [
            ("h", "Running Python"),
            ("c", "python --version      # show the installed version\npython              # start the interactive interpreter (>>>)\npython hello.py     # run a script file\nexit()              # leave the interpreter"),
            ("h", "Syntax rules"),
            ("b", "One statement per line. A line ending in a colon opens an indented block."),
            ("b", "Indent with four spaces. Never mix tabs and spaces."),
            ("b", "Names are case sensitive: score and Score are different."),
            ("b", "Comments start with # and run to the end of the line."),
            ("h", "print()"),
            ("c", 'print("Hello")                  # Hello\nprint("a", "b", sep="-")        # a-b\nprint("Loading", end="...")     # no newline at the end\nprint("Tab\\there\\nNew line")    # escape sequences'),
            ("h", "Reading error messages"),
            ("b", "The last line names the problem (SyntaxError, IndentationError, NameError)."),
            ("b", "The line above points to where it happened. Fix the first error first."),
            ("h", "Common mistakes"),
            ("b", "Forgetting the colon after if, for, while or def."),
            ("b", "Unbalanced quotes or brackets."),
            ("b", "Calling Print instead of print (wrong capital letter)."),
            ("b", "Running the script from a different folder from the file."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: An Informal Introduction to Python (python.org)",
        "url": "https://docs.python.org/3/tutorial/introduction.html",
        "note": "The official Python tutorial opens with a gentle tour of numbers, text and "
        "lists. Reading it now gives you a second explanation of ideas you meet in Modules 1 "
        "and 2.",
    },
}
