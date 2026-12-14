import importlib

_mods = [importlib.import_module(f"m{i:02d}").MODULE for i in range(1, 19)]

COURSE = {
    "code": "R-101",
    "title": "R Programming",
    "subject": "R",
    "fence": "r",
    "ext": "R",
    "tags": ["programming", "r", "data analysis", "statistics", "tidyverse", "dplyr", "ggplot2", "data science"],
    "summary": ("A complete, hands-on introduction to R for data analysis: the language (vectors, lists, data frames, "
                "factors, control flow, functions, the apply family, strings), importing and cleaning data, dplyr, "
                "tidyr and ggplot2, descriptive statistics, probability, hypothesis testing and regression, ending "
                "with exploratory-analysis projects, a capstone report and a final assessment."),
    "description": r"""
## About this course

R is the language of statistics and data analysis. This course takes you from installing R to writing a complete,
reproducible analysis of a real data set, with every concept shown in runnable programs whose exact output is printed
in the lesson.

## Who it is for

Beginners with no programming experience, analysts moving from spreadsheets, and programmers who need R for data work.
School-level arithmetic is enough; every statistical idea is explained when it is first used.

## Prerequisites

- A computer running Windows 10 or later, macOS or Linux on which you can install software.
- R 4.3 or later from CRAN, and an editor: RStudio Desktop or Positron (module 1 shows how).
- The tidyverse packages (`install.packages("tidyverse")`).

## How the course is organised

Eighteen modules: R fundamentals and data structures (1 to 6), functions, the apply family, strings and data
import/cleaning (7 to 10), dplyr, tidyr and ggplot2 (11 to 13), statistics, probability, hypothesis testing and
regression (14 to 16), exploratory data analysis and real-world projects (17) and a capstone project with the final
assessment (18). Each module has concept lessons, a practice lesson with worked solutions, a quiz with an answer key
and an assignment with a rubric and a reference solution. Every module ends with a downloadable file containing all of
its example programs.
""",
    "objectives": [
        "Install R, an IDE and packages on Windows, macOS or Linux and run R scripts.",
        "Use R's data structures: vectors, lists, matrices, data frames and factors.",
        "Write clear R code with conditions, loops, functions and the apply family.",
        "Import, clean, reshape and export real data with base R, readr, dplyr and tidyr.",
        "Create informative charts with ggplot2 and follow good visualisation practice.",
        "Describe data statistically, reason about probability and run and interpret hypothesis tests.",
        "Fit, interpret and check linear and logistic regression models.",
        "Carry out a complete exploratory data analysis and modelling project and report the results.",
    ],
    "duration": "70 hours",
    "modules": _mods,
}
