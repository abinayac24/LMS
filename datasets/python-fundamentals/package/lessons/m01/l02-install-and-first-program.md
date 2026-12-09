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
