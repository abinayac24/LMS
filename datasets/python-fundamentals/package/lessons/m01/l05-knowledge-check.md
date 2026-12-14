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
