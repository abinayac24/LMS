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

#### Example: Environment check

```js
const major = Number(process.versions.node.split(".")[0]);
console.log("Node.js is installed:", typeof process.versions.node === "string");
console.log("Major version at least 18:", major >= 18);
console.log("typeof document:", typeof document);
console.log("typeof require:", typeof require);
```

Expected output:

```text
Node.js is installed: true
Major version at least 18: true
typeof document: undefined
typeof require: function
```

- `process.versions.node` is a string such as `"22.11.0"`; `split(".")[0]` takes the part before the first dot and
  `Number(...)` turns it into a number.
- `console.log` prints its arguments separated by a space.
- `typeof document` is `"undefined"`: there is no DOM in Node.js. In a browser console the same line prints
  `"object"`.
- `typeof require` is `"function"`: CommonJS `require` exists in Node.js scripts but not in a browser.
