from links import *

L1 = {
    "title": "Course Overview and What R Is Used For",
    "minutes": 30,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what R is and the kinds of problems it is designed to solve,
- explain how this course is organised and how you will be assessed,
- check that you have the prerequisites for the course,
- read a very small R program and say what it does.

## What R is

R is a programming language and free software environment built for working with data: importing it, cleaning it, summarising it, modelling it and drawing charts of it. It grew out of the S language developed at Bell Laboratories, and the first public version of R appeared in the mid-1990s, created by Ross Ihaka and Robert Gentleman at the University of Auckland. Today it is maintained by the R Core Team and distributed through **CRAN**, the Comprehensive R Archive Network.

Three things make R different from general-purpose languages such as Java or C:

1. **Vectors are the basic unit.** A single number is a vector of length one, and most operations work on whole vectors at once. `c(1, 2, 3) * 2` doubles every element without a loop.
2. **Data analysis is built in.** Means, medians, standard deviations, linear models, statistical tests and probability distributions are part of the base installation.
3. **A huge package ecosystem.** More than twenty thousand add-on packages on CRAN cover finance, genomics, text mining, spatial data, machine learning and much more. The **tidyverse** collection (dplyr, tidyr, ggplot2, readr, stringr, purrr and others) gives a consistent, readable style for everyday data work, and this course teaches it alongside base R.

## Where R is used

| Field | Typical R work |
|-------|----------------|
| Public health and medicine | clinical trial analysis, epidemiological models, survival analysis |
| Finance and insurance | risk models, time series forecasting, reporting |
| Marketing and e-commerce | customer segmentation, A/B test analysis, dashboards |
| Academic research | reproducible statistical analysis in almost every science |
| Government and NGOs | official statistics, survey analysis, open-data reports |
| Data journalism | cleaning public data sets and publishing charts |

Job titles that list R include data analyst, statistician, biostatistician, research scientist, data scientist and quantitative analyst.

## How this course is organised

The course has eighteen modules that move from the language basics to complete analysis projects:

| Stage | Modules | What you learn |
|-------|---------|----------------|
| Beginner | 1 to 6 | setup, variables, data types, vectors, lists, matrices, data frames, factors, conditions and loops |
| Intermediate | 7 to 10 | functions, the apply family, strings, importing, exporting and cleaning data |
| Advanced | 11 to 13 | dplyr, tidyr and ggplot2 |
| Statistics | 14 to 16 | descriptive statistics, probability, hypothesis testing, regression |
| Projects and industry readiness | 17 and 18 | exploratory data analysis, real-world projects, reproducible reporting, a capstone project and the final assessment |

Every module follows the same pattern:

- **Concept lessons** explain one topic at a time with complete programs, their exact output and a line-by-line explanation.
- **A practice lesson** has graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world scenario, each with a worked solution.
- **A quiz** checks your understanding; the answer key with explanations is at the end of the quiz lesson.
- **An assignment** asks you to write a small program yourself. It comes with requirements, an evaluation rubric worth 100 points, hints and a reference solution.

## Prerequisites

You do not need any previous programming experience. You do need:

- a computer running Windows 10 or later, macOS, or a mainstream Linux distribution, on which you are allowed to install software,
- comfort with files and folders (creating a folder, saving a file, finding it again),
- school-level arithmetic. The statistics modules explain every statistical idea they use; no prior statistics course is assumed.

## A first look at R

Here is a complete R program. You will learn to run it in the next two lessons; for now, read it and compare it with the output.

```r
scores <- c(72, 85, 90, 64, 78)
mean(scores)
```

`c()` combines values into a vector, `<-` stores it under the name `scores`, and `mean()` computes the average. When R runs a script with `Rscript`, values are only shown when you ask for them with `print()` or `cat()`, which is why the runnable example below uses `cat()`.

## Common mistakes

- **Thinking R is only for statisticians.** R is a full programming language with functions, loops, error handling and packages. You will write real programs in it.
- **Confusing R with RStudio.** R is the language and the engine that runs your code. RStudio and Positron are editors (IDEs) that *use* R. Installing an editor without installing R does not work.
- **Learning only the tidyverse or only base R.** Real projects mix both. Base R is always available; the tidyverse makes data work shorter and clearer. This course teaches both and says when to use which.

## Key points

- R is a free language and environment designed for data analysis, statistics and graphics.
- Vectors, built-in statistics and the package ecosystem are its main strengths.
- The course moves from basics to statistics and full projects, with practice, a quiz and an assignment in every module.
""",
    "code": [
        {
            "name": "Summarising five exam scores",
            "source": r"""
scores <- c(72, 85, 90, 64, 78)
cat("Number of scores:", length(scores), "\n")
cat("Average score:", mean(scores), "\n")
cat("Highest score:", max(scores), "\n")
cat("Lowest score:", min(scores), "\n")
""",
            "output": """Number of scores: 5
Average score: 77.8
Highest score: 90
Lowest score: 64""",
            "explain": r"""
- Line 1 creates a numeric vector of five scores with `c()` and stores it in `scores` using the assignment arrow `<-`.
- `length()` counts the elements; `mean()`, `max()` and `min()` compute the average (389 / 5 = 77.8), the largest and the smallest value.
- `cat()` writes its arguments separated by single spaces. The final `"\n"` ends the line. (Because `cat()` puts a space between arguments, there is an invisible space before each line break; it does no harm.)
""",
        }
    ],
    "links": [RPROJ, CRAN, V_FCC],
}

L2 = {
    "title": "Installing R, RStudio and Positron",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- install R from CRAN on Windows, macOS or Linux using the official installers,
- install an editor: RStudio Desktop or Positron,
- install and load packages such as the tidyverse,
- check which version of R you are running and whether a package is available.

## Step 1: install R itself

R is distributed by CRAN. Always download it from CRAN (or your Linux distribution's official repositories), never from a third-party download site.

### Windows

1. Open the CRAN page "R for Windows" (link below) and choose **base**, then **Download R-x.y.z for Windows**.
2. Run the downloaded `.exe` installer and accept the defaults. It installs R in `C:\Program Files\R\R-x.y.z`.
3. Optional but recommended: install **Rtools** from the same CRAN page if you later need to build packages from source.

### macOS

1. Open "R for macOS" on CRAN.
2. Download the `.pkg` that matches your processor: **arm64** for Apple silicon (M1 and later), **x86_64** for Intel Macs. Choosing the wrong one gives an error or very slow emulation.
3. Open the `.pkg` and follow the installer.

### Linux

CRAN provides instructions for Debian, Ubuntu, Fedora, Red Hat and openSUSE on its "R for Linux" page. On Ubuntu the usual route is to add the CRAN repository described there and then run:

```bash
sudo apt update
sudo apt install r-base r-base-dev
```

`r-base-dev` adds compilers and headers that some packages need when they are installed from source.

### Check the installation

Open a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS and Linux) and type:

```bash
R --version
Rscript --version
```

Both should report the same version, for example `R version 4.4.1`. On Windows, if the command is not found, either add `C:\Program Files\R\R-x.y.z\bin` to the `PATH` environment variable or simply run R from the Start menu and the editor.

## Step 2: install an editor

You can write R in any text editor, but an IDE (integrated development environment) shows your files, the console, plots, help pages and variables side by side.

| Editor | From | Notes |
|--------|------|-------|
| RStudio Desktop | Posit (posit.co) | The long-established R IDE. Projects, plots pane, environment pane, built-in help. |
| Positron | Posit (positron.posit.co) | A newer data-science IDE built on the same foundations as Visual Studio Code; supports R and Python. |

Install R **first**, then the editor. Both editors detect the R installation automatically. In RStudio, check **Tools > Global Options > General > R version**; in Positron the interpreter selector shows the R version in use.

The screen of either editor has four main areas: the **source editor** (your `.R` files), the **console** (where code runs), the **environment/variables** pane, and a pane for **files, plots, packages and help**.

## Step 3: install packages

A package is a bundle of functions, data and documentation. Base R already includes packages such as `stats`, `utils` and `graphics`. Others are installed from CRAN once per computer and loaded in every script that uses them:

```r
install.packages("tidyverse")   # once: downloads and installs dplyr, ggplot2, tidyr, readr ...
library(dplyr)                   # every session: makes the functions available
```

- `install.packages()` needs an internet connection and writes to your personal library folder. Never put it inside a script that others will run repeatedly.
- `library()` loads an installed package. If the package is missing you get `there is no package called 'dplyr'`.
- `requireNamespace("dplyr", quietly = TRUE)` returns `TRUE` or `FALSE` instead of failing, which is useful for checks.
- When a package is loaded it may print messages (for example that some functions mask others). Wrap the call as `suppressPackageStartupMessages(library(dplyr))` to keep script output clean. The examples in this course do this.

To keep packages current, run `update.packages()` occasionally. When R itself is upgraded to a new minor version (4.4 to 4.5, for example) packages must be reinstalled for the new version.

## The version of R used in this course

The examples were written for **R 4.4** with the tidyverse packages dplyr, tidyr, ggplot2, readr, tibble, stringr, purrr and lubridate. Any R 4.3 or later should give the same results. The example below prints the version and checks which tidyverse packages are available.

## Common mistakes

- **Installing RStudio or Positron but not R.** The editor will report that no R installation was found. Install R from CRAN first.
- **Wrong macOS build.** Apple silicon needs the arm64 package; the Intel build runs slowly under emulation and some packages fail.
- **Calling `install.packages()` in every script.** It reinstalls the package each time and fails without internet access. Install once; use `library()` in scripts.
- **Forgetting quotes.** `install.packages(dplyr)` fails because R looks for a variable called `dplyr`. Package names are strings when installing: `install.packages("dplyr")`.
- **Ignoring the "package was built under R version" warning.** It means your R is older than the package expects. Upgrade R when you can.

## Key points

- Download R only from CRAN or the official Linux repositories, then install RStudio or Positron.
- Install packages once with `install.packages("name")`; load them in each script with `library(name)`.
- `R --version` and `getRversion()` tell you which version you are running.
""",
    "code": [
        {
            "name": "Checking your R version and installed packages",
            "source": r"""
version_text <- paste(R.version$major, R.version$minor, sep = ".")
cat("Running R", version_text, "\n")
cat("At least R 4.1:", getRversion() >= "4.1.0", "\n")

pkgs <- c("dplyr", "ggplot2", "tidyr", "readr")
for (p in pkgs) {
  status <- if (requireNamespace(p, quietly = TRUE)) "installed" else "missing"
  cat(sprintf("%-8s %s\n", p, status))
}
""",
            "output": """Running R 4.4.1
At least R 4.1: TRUE
dplyr    installed
ggplot2  installed
tidyr    installed
readr    installed""",
            "explain": r"""
- `R.version` is a list describing the running R; its `major` and `minor` parts are joined with `paste(..., sep = ".")`. On your computer the first line shows your own version (for example `4.5.0`).
- `getRversion()` returns a version object that can be compared with a string such as `"4.1.0"`; the comparison gives `TRUE` or `FALSE`.
- The loop visits each package name. `requireNamespace(p, quietly = TRUE)` returns `TRUE` when the package is installed, without loading it into the search path and without printing messages.
- `sprintf("%-8s %s\n", ...)` left-aligns the name in a field 8 characters wide so the second column lines up. If a package shows `missing`, install it with `install.packages()`.
""",
        }
    ],
    "links": [WIN, MAC, LINUX, RSTUDIO, POSITRON, TIDYVERSE],
}

L3 = {
    "title": "Your First R Script and Running the Examples",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- run R code in the console and as a script with `Rscript`,
- explain the difference between `print()` and `cat()`,
- write comments and find help for any function,
- run the downloadable example files that come with every module.

## The console and scripts

There are two ways to run R code.

- **Interactively in the console.** Type `2 + 3` after the `>` prompt and press Enter; R prints `[1] 5`. The console automatically prints the value of every expression you type. This is ideal for quick experiments.
- **As a script.** Save code in a file whose name ends in `.R`, for example `hello.R`, and run the whole file. In RStudio press **Source** (or Ctrl+Shift+S / Cmd+Shift+S); in Positron use **Run R File**; in a terminal type:

```bash
Rscript hello.R
```

When R runs a file with `Rscript`, it does **not** print the value of each line automatically. A line that just says `mean(scores)` computes the mean and throws it away. Use `print()` or `cat()` to show results. This is the most common surprise for beginners, and it is why every example in this course prints explicitly.

## print() versus cat()

| | `print(x)` | `cat(...)` |
|---|---|---|
| Purpose | show an object the way the console does | write plain text |
| Output for a string | `[1] "Hello"` with quotes and an index | `Hello` without quotes |
| Line break | added automatically | only when you write `"\n"` |
| Works with data frames, lists | yes | no (vectors only) |

The `[1]` in front of printed output is an **index**: it tells you that the first value on that line is element number 1 of the vector. Long vectors wrap onto several lines, each starting with the index of its first element, for example `[13]`.

## Comments and layout

Everything after `#` on a line is a comment and is ignored by R. Use comments to explain *why* the code does something:

```r
# convert the price from cents to euros before rounding
price <- cents / 100
```

The tidyverse style guide, which this course follows, uses two spaces for indentation, spaces around `<-` and operators, and lower-case names with underscores (`total_price`).

## Getting help

| You type | You get |
|----------|---------|
| `?mean` or `help(mean)` | the help page for `mean` |
| `??regression` | a search of all installed help pages |
| `example(mean)` | runs the examples at the bottom of the help page |
| `args(round)` | the arguments a function accepts |

Every help page has the same sections: Description, Usage, Arguments, Value, Details and Examples. Reading the **Arguments** and **Value** sections answers most questions.

## Command-line arguments

A script can receive values from the command line, which is how R programs are automated in real pipelines. `commandArgs(trailingOnly = TRUE)` returns the extra words typed after the file name as a character vector:

```bash
Rscript greet.R Priya
```

The second example below uses this.

## How to run the downloadable examples

The last lesson of every module has a resource called **Module N source code (all examples)**. It is a text file that contains every program of the module, each starting with a header line such as:

```text
=== Summarising five exam scores [m01-l01-c1]  ===
```

To run an example:

1. Create a folder for the course, for example `r-course/m01`.
2. Copy the code under one header into a new file in that folder and save it as `main.R` (or the file name shown in the header).
3. If the example lists a **supporting file** (usually a `.csv`), save it in the same folder under the name given.
4. In a terminal, change to that folder and run `Rscript main.R`, or open the file in RStudio/Positron, set the working directory to the file's folder (**Session > Set Working Directory > To Source File Location** in RStudio) and press Source.
5. Compare what you see with the **Expected output** in the lesson.

The examples were produced with R 4.4 and print explicitly, so your output should match exactly. Charts are written to image files (for example `plot.png`) in the working folder rather than shown in a window.

## Common mistakes

- **Expecting a script to print values automatically.** Use `print()` or `cat()`.
- **Forgetting `"\n"` with `cat()`.** Two `cat()` calls without a line break run together on one line.
- **Running a script from the wrong folder.** Files are read and written relative to the *working directory*. `getwd()` shows it; `setwd()` changes it. Prefer running scripts from their own folder over hard-coding `setwd()` paths.
- **Curly quotes.** Code copied from a word processor may contain typographic quotes (“ ”) that R does not accept. Use a code editor.

## Key points

- The console prints values automatically; `Rscript` does not.
- `print()` shows R objects with index and quotes; `cat()` writes plain text.
- Use `?name` for help, `#` for comments, and `commandArgs(trailingOnly = TRUE)` for command-line input.
""",
    "code": [
        {
            "name": "Hello R: print and cat",
            "source": r"""
# hello.R - a first R script
print("Hello, R!")
cat("Hello, R!\n")

message_text <- "R is ready"
print(message_text)

print(2 + 3 * 4)
print(sqrt(16))
cat("Two plus two is", 2 + 2, "\n")
""",
            "output": """[1] "Hello, R!"
Hello, R!
[1] "R is ready"
[1] 14
[1] 4
Two plus two is 4""",
            "explain": r"""
- The first line is a comment and does nothing.
- `print("Hello, R!")` shows a character vector the way the console does: index `[1]` and quotes.
- `cat("Hello, R!\n")` writes the plain text and the newline you asked for.
- `message_text <- "R is ready"` stores a string; `print()` displays it.
- `2 + 3 * 4` follows normal precedence (multiplication first), giving 14; `sqrt(16)` is 4.
- `cat()` joins its three arguments with spaces: the text, the number 4 and the newline.
""",
        },
        {
            "name": "Greeting from a command-line argument",
            "args": ["Priya"],
            "source": r"""
args <- commandArgs(trailingOnly = TRUE)
name <- if (length(args) > 0) args[1] else "learner"
cat("Hello,", name, "\n")
cat("You passed", length(args), "argument(s)\n")
""",
            "output": """Hello, Priya
You passed 1 argument(s)""",
            "explain": r"""
- The program was run as `Rscript main.R Priya`.
- `commandArgs(trailingOnly = TRUE)` returns only the words after the file name: here the character vector `"Priya"`.
- `if (...) ... else ...` is an expression in R, so its result can be assigned. With no arguments `name` would be `"learner"`.
- `args[1]` takes the first element (R counts from 1).
""",
        },
    ],
    "links": [INTRO, MANUALS],
}

PRACTICE = {
    "title": "Practice: First Steps in R",
    "minutes": 40,
    "body": r"""
## Learning objectives

- Run short R scripts and check their output.
- Use `print()`, `cat()` and `sprintf()` correctly.
- Read an error message and fix a broken script.

## Exercises

### Exercise 1 (beginner): about me
Write a script that stores your name, your city and the year you started learning R in three variables, then prints one sentence with `cat()`, for example `Asha from Pune started R in 2026`.

### Exercise 2 (beginner): circle calculator
Store a radius of 3 in a variable and print the circumference (2 pi r) and the area (pi r squared). R has a built-in constant `pi`. Print each value with two decimals using `sprintf("%.2f", x)`.

### Exercise 3 (intermediate): restaurant bill
A bill is 48.50 for food and 6.20 for drinks. Tax is 5 percent of the total, and the group wants to tip 10 percent of the amount *after* tax and split the result between 3 people. Print every step with two decimals.

### Exercise 4 (intermediate, debugging)
This script should print the average of three temperatures but stops with an error. Find the two mistakes.

```r
temps <- c(21.5, 23.0 24.5)
cat("Average:", Mean(temps), "\n")
```

### Exercise 5 (advanced): a script with arguments
Write `convert.R` that takes a distance in kilometres from the command line (for example `Rscript convert.R 42.195`), converts it to miles (1 km = 0.621371 miles) and prints both values. If no argument is given, use 10. Hint: command-line arguments arrive as text; convert with `as.numeric()`.

### Real-world scenario
A shop manager sends you daily sales of 1250, 980, 1430, 1105 and 1620 units for one week (Monday to Friday). Write a script that prints the total, the average per day and the best day's figure, so that the manager can paste it into an email.

## Worked solutions

Try every exercise before reading on. Solutions to the programs are below as runnable examples.

- **Exercise 1** is solved by `name <- "Asha"; city <- "Pune"; year <- 2026; cat(name, "from", city, "started R in", year, "\n")`.
- **Exercise 4**: a comma is missing between `23.0` and `24.5` (R reports `unexpected numeric constant`), and R is case-sensitive: the function is `mean`, not `Mean` (R would report `could not find function "Mean"`). The corrected script is the third example below.
""",
    "code": [
        {
            "name": "Exercise 2 solution: circle calculator",
            "source": r"""
radius <- 3
circumference <- 2 * pi * radius
area <- pi * radius^2
cat(sprintf("Radius: %d\n", radius))
cat(sprintf("Circumference: %.2f\n", circumference))
cat(sprintf("Area: %.2f\n", area))
""",
            "output": """Radius: 3
Circumference: 18.85
Area: 28.27""",
            "explain": r"""
- `radius <- 3` stores a double (a decimal number). `sprintf("%d", 3)` still works because the value is a whole number; for a value such as 2.5 you must use `%f` or `%g`.
- `^` is the power operator. 2 x pi x 3 = 18.8496... and pi x 9 = 28.2743..., shown with two decimals by `%.2f`.
""",
        },
        {
            "name": "Exercise 3 solution: restaurant bill",
            "source": r"""
food <- 48.50
drinks <- 6.20
subtotal <- food + drinks
tax <- subtotal * 0.05
after_tax <- subtotal + tax
tip <- after_tax * 0.10
total <- after_tax + tip
per_person <- total / 3
cat(sprintf("Subtotal:   %6.2f\n", subtotal))
cat(sprintf("Tax (5%%):   %6.2f\n", tax))
cat(sprintf("Tip (10%%):  %6.2f\n", tip))
cat(sprintf("Total:      %6.2f\n", total))
cat(sprintf("Per person: %6.2f\n", per_person))
""",
            "output": """Subtotal:    54.70
Tax (5%):     2.74
Tip (10%):    5.74
Total:       63.18
Per person:  21.06""",
            "explain": r"""
- Each step is stored in its own variable so it can be checked: 54.70, tax 2.735, after tax 57.435, tip 5.7435, total 63.1785, per person 21.0595.
- `%6.2f` prints the number with two decimals right-aligned in 6 characters, so the column lines up. `%%` prints a literal percent sign inside `sprintf()`.
- Rounding happens only when printing; the calculation keeps full precision. The tax is 2.735 in exact arithmetic (stored in binary as a hair above that), so it prints as 2.74.
""",
        },
        {
            "name": "Exercise 4 solution: corrected average",
            "source": r"""
temps <- c(21.5, 23.0, 24.5)
cat("Average:", mean(temps), "\n")
""",
            "output": "Average: 23",
            "explain": "The missing comma is added and `Mean` becomes `mean`. The average of 21.5, 23 and 24.5 is exactly 23, and `cat()` prints it without decimals.",
        },
        {
            "name": "Exercise 5 solution: kilometres to miles",
            "args": ["42.195"],
            "source": r"""
args <- commandArgs(trailingOnly = TRUE)
km <- if (length(args) > 0) as.numeric(args[1]) else 10
miles <- km * 0.621371
cat(sprintf("%.3f km = %.2f miles\n", km, miles))
""",
            "output": "42.195 km = 26.22 miles",
            "explain": "The script was run as `Rscript main.R 42.195`. `as.numeric()` turns the text `\"42.195\"` into a number. 42.195 x 0.621371 = 26.218..., printed with two decimals.",
        },
        {
            "name": "Real-world scenario solution: weekly sales summary",
            "source": r"""
sales <- c(Mon = 1250, Tue = 980, Wed = 1430, Thu = 1105, Fri = 1620)
cat("Weekly sales report\n")
cat("Total units:", sum(sales), "\n")
cat("Average per day:", mean(sales), "\n")
cat("Best day:", names(sales)[which.max(sales)], "with", max(sales), "units\n")
""",
            "output": """Weekly sales report
Total units: 6385
Average per day: 1277
Best day: Fri with 1620 units""",
            "explain": r"""
- The vector has **names** (`Mon`, `Tue`, ...), which you will study in module 3.
- `sum()` adds the values (6385) and `mean()` divides by 5 (1277).
- `which.max()` returns the position of the largest value, and `names(sales)[...]` looks up the day name at that position.
""",
        },
    ],
}

QUIZ = {
    "title": "Quiz: Getting Started with R",
    "minutes": 20,
    "body": r"""
## Learning objectives

- Check your understanding of R, its tools and how scripts produce output.

Answer every question, then compare with the answer key at the end.
""",
    "quiz": [
        {"type": "mcq", "q": "Where should you download R from?",
         "options": ["Any software download site", "CRAN or your Linux distribution's official repository",
                     "The RStudio website only", "The Python Package Index"],
         "answer": 1, "explain": "R is distributed by CRAN; Linux distributions also package it. RStudio and Positron are editors, not R itself."},
        {"type": "truefalse", "q": "Installing RStudio Desktop also installs R.", "answer": False,
         "explain": "RStudio needs an existing R installation. Install R first, then the editor."},
        {"type": "output", "q": "What does this script print when run with `Rscript`?",
         "code": "x <- 10\nx * 2\nprint(x + 1)",
         "answer": "`[1] 11` only.",
         "explain": "Rscript does not auto-print. The line `x * 2` is computed and discarded; only the explicit `print()` produces output."},
        {"type": "mcq", "q": "Which call installs the dplyr package?",
         "options": ["library(dplyr)", "install.packages(dplyr)", "install.packages(\"dplyr\")", "require.install(\"dplyr\")"],
         "answer": 2, "explain": "`install.packages()` takes the package name as a string. `library()` only loads a package that is already installed."},
        {"type": "multi", "q": "Which statements about `cat()` are true?",
         "options": ["It prints strings without quotes", "It adds a newline automatically",
                     "It separates its arguments with a space by default", "It can print a whole data frame neatly"],
         "answer": [0, 2], "explain": "`cat()` writes plain text separated by spaces (`sep = \" \"`). It does not add a newline unless you include `\"\\n\"`, and it cannot print data frames (use `print()`)."},
        {"type": "fill", "q": "To open the help page for the function `round`, type `____round` in the console.",
         "answer": "`?` (or use `help(round)`)", "explain": "`?name` opens the help page; `??term` searches all help pages."},
        {"type": "debug", "q": "This line fails with `could not find function \"Print\"`. Why?",
         "code": "Print(\"done\")", "answer": "R is case-sensitive; the function is `print`.",
         "explain": "Function and variable names must match exactly, including capital letters."},
        {"type": "short", "q": "What does the `[1]` mean in the output `[1] 42`?",
         "answer": "It is the index of the first element shown on that line: 42 is element 1 of a vector.",
         "explain": "R prints vectors with the index of the first value on each line, which helps when long vectors wrap."},
        {"type": "mcq", "q": "A Mac with an M2 processor needs which R installer?",
         "options": ["x86_64 .pkg", "arm64 .pkg", "Windows .exe", "Any of them"],
         "answer": 1, "explain": "Apple silicon (M1, M2, M3 ...) uses the arm64 build; the x86_64 build is for Intel Macs."},
        {"type": "truefalse", "q": "`commandArgs(trailingOnly = TRUE)` returns the command-line words after the script name as a character vector.",
         "answer": True, "explain": "Each word is a string; convert numbers with `as.numeric()`."},
    ],
}

ASSIGN = {
    "title": "Assignment: A Personal Study Planner Script",
    "minutes": 60,
    "body": r"""
## Learning objectives

- Write and run a complete R script from scratch.
- Combine variables, arithmetic, `cat()` and `sprintf()` to produce a readable report.
""",
    "assignment": {
        "title": "Study planner",
        "brief": "You plan to finish this course in a fixed number of weeks. Write a script that stores the plan in variables and prints a short, well-formatted study plan.",
        "requirements": [
            "Store the course name, the total course hours (60), the number of weeks (12) and the number of study days per week (5) in variables.",
            "Compute the hours per week and the minutes per study day.",
            "Print a title line, then one line per value, using `sprintf()` so that numbers show one decimal where needed.",
            "Print the date-free finishing message `Plan complete: <weeks> weeks of study`.",
            "Add at least three comments that explain the calculations.",
        ],
        "rubric": [("Script runs without errors with Rscript", 20), ("Correct calculations", 25),
                   ("Clear, aligned output using sprintf()", 20), ("Meaningful variable names", 15),
                   ("Helpful comments", 10), ("Final message printed exactly as specified", 10)],
        "hints": ["Hours per week = total hours / weeks.", "Minutes per day = hours per week x 60 / days per week.",
                  "Use `%-20s` to left-align labels in a 20-character column."],
        "solution": {
            "name": "Study planner",
            "source": r"""
# Inputs of the plan
course <- "R Programming"
total_hours <- 60
weeks <- 12
days_per_week <- 5

# Hours to study every week
hours_per_week <- total_hours / weeks
# Convert one week's hours to minutes and spread them over the study days
minutes_per_day <- hours_per_week * 60 / days_per_week

cat("Study plan for", course, "\n")
cat(sprintf("%-20s %d\n", "Total hours:", total_hours))
cat(sprintf("%-20s %d\n", "Weeks:", weeks))
cat(sprintf("%-20s %.1f\n", "Hours per week:", hours_per_week))
cat(sprintf("%-20s %.1f\n", "Minutes per day:", minutes_per_day))
# Final summary line
cat(sprintf("Plan complete: %d weeks of study\n", weeks))
""",
            "output": """Study plan for R Programming
Total hours:         60
Weeks:               12
Hours per week:      5.0
Minutes per day:     60.0
Plan complete: 12 weeks of study""",
            "explain": "60 / 12 = 5 hours per week; 5 x 60 / 5 = 60 minutes per day. `%-20s` pads each label to 20 characters so the values line up; `%d` works for whole-number doubles.",
        },
    },
}

MODULE = {
    "title": "Getting Started with R",
    "description": "What R is, how the course works, installing R, RStudio or Positron and packages, and running your first scripts.",
    "sections": [
        {"title": "Concepts", "description": "Course overview, installation and first scripts.", "lessons": [L1, L2, L3]},
        {"title": "Practice", "description": "Exercises with worked solutions.", "lessons": [PRACTICE]},
        {"title": "Assessment", "description": "Quiz and assignment.", "lessons": [QUIZ, ASSIGN]},
    ],
}
