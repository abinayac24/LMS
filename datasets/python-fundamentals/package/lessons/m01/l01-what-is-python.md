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
