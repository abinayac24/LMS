from links import *

L1 = {
    "title": "Variables and Assignment",
    "minutes": 35,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- create and update variables with the assignment operator `<-`,
- choose valid, readable variable names,
- list, test for and remove variables in the workspace,
- explain why R code usually uses `<-` instead of `=`.

## What a variable is

A variable is a name that refers to a value stored in memory. You create one by **assigning** a value to a name:

```r
city <- "Chennai"
population_millions <- 11.5
```

Read `<-` as "gets": *city gets "Chennai"*. The value on the right is computed first and then stored under the name on the left. Assigning again replaces the old value; R does not ask you to declare a type beforehand, and the same name can later hold a different kind of value.

## Three assignment operators

| Operator | Example | Comment |
|----------|---------|---------|
| `<-` | `x <- 5` | The standard in R code and in this course |
| `=` | `x = 5` | Works at the top level, but `=` is also used to name function arguments, so mixing the two is confusing |
| `->` | `5 -> x` | Right assignment; legal but rarely used |

Inside a function call, `=` *names an argument*: `round(3.14159, digits = 2)`. Writing `round(3.14159, digits <- 2)` would also create a variable called `digits` in your workspace, which is rarely what you want. Use `<-` for assignment and `=` for arguments. RStudio and Positron insert `<-` with **Alt + -** (Option + - on macOS).

## Naming rules

A valid name:

- contains letters, digits, dots `.` and underscores `_`,
- starts with a letter, or with a dot that is not followed by a digit,
- is not a **reserved word** such as `if`, `else`, `for`, `while`, `function`, `TRUE`, `FALSE`, `NULL`, `NA`, `Inf`, `NaN`.

R is **case-sensitive**: `Total`, `total` and `TOTAL` are three different variables.

| Name | Valid? | Why |
|------|--------|-----|
| `total_sales` | yes | recommended snake_case style |
| `totalSales` | yes | camelCase also works; be consistent |
| `sales.2026` | yes | dots are allowed (common in older code) |
| `2026_sales` | no | starts with a digit |
| `total sales` | no | contains a space |
| `if` | no | reserved word |

A name that breaks the rules can still be used inside backticks, for example `` `total sales` <- 10 ``. You will meet backticks again when data files contain column names with spaces.

Good names describe the content (`monthly_rent`, not `x2`). Avoid reusing the names of common functions such as `c`, `t`, `mean` or `data`: R will usually still find the function, but the code becomes hard to read.

## The workspace

Every variable you create in a session lives in the **global environment**, also called the workspace.

| Function | What it does |
|----------|--------------|
| `ls()` | names of all variables, sorted |
| `exists("x")` | `TRUE` if a variable called `x` can be found |
| `rm(x)` | removes `x` |
| `rm(list = ls())` | removes everything (use with care) |

RStudio and Positron show the same information in the Environment/Variables pane.

## Updating a variable

Because the right-hand side is evaluated first, a variable can appear on both sides:

```r
count <- 10
count <- count + 1   # now 11
```

R has no `+=` or `++` operators; always write the full expression.

## Multiple values in one variable

A single name can hold many values; that is a *vector*, the subject of module 3. For now, remember that `c(4, 8, 15)` creates one value made of three numbers.

## Common mistakes

- **Spaces inside the arrow.** `x < - 5` is parsed as "is `x` less than minus 5?" and returns `TRUE` or `FALSE` instead of assigning. Always write `<-` without a space.
- **Using a variable before creating it.** R reports `object 'total' not found`. Check spelling and capital letters.
- **Accidentally overwriting a function name.** `c <- 3` works, but later code that calls `c(1, 2)` becomes confusing to read.
- **Relying on leftover variables.** A script that works only because a variable was created earlier in the console will fail when run with `Rscript`. Restart R (Session > Restart R) and run the whole script to check.
""",
    "code": [
        {
            "name": "Creating and updating variables",
            "source": r"""
city <- "Chennai"
population_millions <- 11.5
year = 2026
cat(city, "has about", population_millions, "million people in", year, "\n")

population_millions <- population_millions + 0.2
cat("Updated estimate:", population_millions, "million\n")

Year <- 1999
cat("year and Year are different:", year, Year, "\n")
""",
            "output": """Chennai has about 11.5 million people in 2026
Updated estimate: 11.7 million
year and Year are different: 2026 1999""",
            "explain": r"""
- `<-` and `=` both assign at the top level; the course uses `<-`.
- `population_millions + 0.2` is computed first, then stored back under the same name.
- `year` and `Year` differ only in the capital letter, so they are two separate variables.
""",
        },
        {
            "name": "Swapping two values and cleaning the workspace",
            "source": r"""
a <- 5
b <- 8
temp <- a
a <- b
b <- temp
cat("a =", a, "and b =", b, "\n")

rm(temp)
cat("temp still exists:", exists("temp"), "\n")
cat("a still exists:", exists("a"), "\n")
""",
            "output": """a = 8 and b = 5
temp still exists: FALSE
a still exists: TRUE""",
            "explain": r"""
- To swap two values you need a temporary variable; otherwise the first assignment would overwrite a value you still need.
- `rm(temp)` deletes the helper variable, and `exists("temp")` (the name is a string) confirms it has gone.
""",
        },
    ],
    "links": [INTRO, RLANG],
}

L2 = {
    "title": "Data Types and Type Conversion",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- name R's basic data types and identify them with `class()` and `typeof()`,
- convert between types with the `as.*()` functions and test them with `is.*()`,
- explain the special values `NA`, `NULL`, `NaN` and `Inf`,
- avoid the classic floating-point comparison trap.

## The atomic types

Every value in R has a type. The five you will use are:

| Type (`typeof`) | `class` | Example | Notes |
|-----------------|---------|---------|-------|
| double | numeric | `3.14`, `42`, `1e6` | the default for numbers, about 15-16 significant digits |
| integer | integer | `42L` | whole numbers; the `L` suffix makes an integer |
| character | character | `"R"`, `'data'` | text; single or double quotes |
| logical | logical | `TRUE`, `FALSE`, `NA` | results of comparisons |
| complex | complex | `2+3i` | rarely needed in data analysis |

(A sixth type, `raw`, holds bytes and is used for binary data.)

Note that `42` is a **double**, not an integer. R creates integers only when you write `42L`, use `:` (as in `1:10`) or call functions that return counts. In practice the difference rarely matters, but it explains output such as `typeof(5)` being `"double"`.

- `class(x)` tells you how R will treat the object (it is what functions such as `print()` and `summary()` look at). For data frames and factors, which you meet later, it differs from the storage type.
- `typeof(x)` gives the low-level storage type.
- `is.numeric(x)`, `is.character(x)`, `is.logical(x)` and friends answer yes/no questions.

## Converting between types

The `as.*()` functions convert:

| Function | Example | Result |
|----------|---------|--------|
| `as.numeric()` | `as.numeric("3.5")` | `3.5` |
| `as.integer()` | `as.integer(3.9)` | `3` (truncates toward zero) |
| `as.character()` | `as.character(99)` | `"99"` |
| `as.logical()` | `as.logical("TRUE")` | `TRUE`; also accepts `"true"`, `"T"`, `"false"`, `"F"` |

A conversion that cannot succeed produces `NA` with a warning such as `NAs introduced by coercion`. Data imported from files often arrives as text, so these functions are used constantly in data cleaning.

R also converts **implicitly**. When different types are combined, everything is promoted to the most flexible type in the order logical < integer < double < character:

```r
c(TRUE, 2L, 3.5)    # double:    1.0 2.0 3.5
c(1, "a")           # character: "1" "a"
TRUE + TRUE         # 2, because TRUE counts as 1 and FALSE as 0
```

The last rule is very useful: `sum(x > 10)` counts how many values exceed 10.

## Special values

| Value | Meaning | Test with |
|-------|---------|-----------|
| `NA` | missing value ("not available") | `is.na(x)` |
| `NULL` | the absence of any object; length 0 | `is.null(x)` |
| `NaN` | "not a number", e.g. `0 / 0` | `is.nan(x)` |
| `Inf`, `-Inf` | infinity, e.g. `1 / 0` | `is.infinite(x)` |

`NA` is contagious: `NA + 1` is `NA`, and `x == NA` is always `NA`, never `TRUE`. Always use `is.na()`. Many summary functions have an `na.rm = TRUE` argument to skip missing values.

## Floating-point numbers

Doubles are stored in binary, so most decimal fractions are approximations. `0.1 + 0.2` is very slightly more than `0.3`, so `0.1 + 0.2 == 0.3` is `FALSE`. Compare decimals with a tolerance:

```r
isTRUE(all.equal(0.1 + 0.2, 0.3))   # TRUE
abs((0.1 + 0.2) - 0.3) < 1e-9       # TRUE
```

Integers are exact but limited to about plus or minus 2.1 billion (`.Machine$integer.max`). Adding past that limit gives `NA` with a warning; doubles hold whole numbers exactly up to 2^53.

## Common mistakes

- **Comparing with `== NA`.** The result is `NA`. Use `is.na(x)`.
- **Numbers stored as text.** `"10" + 5` fails with `non-numeric argument to binary operator`. Convert with `as.numeric()` first.
- **`as.numeric()` on a factor.** You will meet factors in module 5; converting one directly returns its internal codes, not its labels.
- **Testing decimals with `==`.** Use `all.equal()` or a tolerance.
""",
    "code": [
        {
            "name": "Inspecting types with class and typeof",
            "source": r"""
values <- list(3.14, 42L, "R", TRUE, 2+3i)
for (v in values) {
  cat(sprintf("%-6s class=%-10s typeof=%s\n", format(v), class(v), typeof(v)))
}
cat("typeof(42) is", typeof(42), "\n")
cat("is.numeric(42L):", is.numeric(42L), "\n")
""",
            "output": """3.14   class=numeric    typeof=double
42     class=integer    typeof=integer
R      class=character  typeof=character
TRUE   class=logical    typeof=logical
2+3i   class=complex    typeof=complex
typeof(42) is double
is.numeric(42L): TRUE""",
            "explain": r"""
- A `list` can hold values of different types; the `for` loop visits each one (loops are covered in module 6).
- `format(v)` turns any value into text so it can be placed in the `%-6s` field.
- `42` without `L` is a double. `is.numeric()` is `TRUE` for both integers and doubles.
""",
        },
        {
            "name": "Converting between types",
            "source": r"""
print(as.integer("42") + 1L)
print(as.numeric("3.5") * 2)
print(as.character(99))
print(as.logical(c("TRUE", "false", "yes")))
print(as.integer(3.9))
print(c(TRUE, 2L, 3.5))
print(TRUE + TRUE)

x <- suppressWarnings(as.numeric("abc"))
print(x)
print(is.na(x))
""",
            "output": """[1] 43
[1] 7
[1] "99"
[1]  TRUE FALSE    NA
[1] 3
[1] 1.0 2.0 3.5
[1] 2
[1] NA
[1] TRUE""",
            "explain": r"""
- `as.integer("42") + 1L` gives the integer 43; `as.numeric("3.5") * 2` gives 7 (R prints whole doubles without decimals).
- `as.logical()` understands `"TRUE"` and `"false"` but not `"yes"`, which becomes `NA`. Logical values are printed right-aligned in a common width.
- `as.integer(3.9)` truncates to 3; it does not round.
- `c(TRUE, 2L, 3.5)` is promoted to double; R prints all elements with the same number of decimals, hence `1.0 2.0 3.5`.
- `suppressWarnings()` hides the "NAs introduced by coercion" warning, because we already expect it; `is.na()` confirms the result is missing.
""",
        },
        {
            "name": "Special values and floating-point comparison",
            "source": r"""
print(1 / 0)
print(-1 / 0)
print(0 / 0)
print(NA + 1)
print(0.1 + 0.2 == 0.3)
print(isTRUE(all.equal(0.1 + 0.2, 0.3)))
print(sqrt(2)^2 - 2)
print(.Machine$integer.max)
print(length(NULL))
""",
            "output": """[1] Inf
[1] -Inf
[1] NaN
[1] NA
[1] FALSE
[1] TRUE
[1] 4.440892e-16
[1] 2147483647
[1] 0""",
            "explain": r"""
- Dividing by zero gives `Inf` or `-Inf`; `0 / 0` is undefined and gives `NaN`.
- Any arithmetic with `NA` gives `NA`.
- `0.1 + 0.2 == 0.3` is `FALSE` because of binary rounding; `all.equal()` compares with a small tolerance and `isTRUE()` turns its result into a clean `TRUE`/`FALSE`.
- `sqrt(2)^2 - 2` is not exactly 0 but 4.44 x 10^-16, printed in scientific notation.
- `NULL` has length 0: it is "nothing", unlike `NA`, which is "a value we do not know".
""",
        },
    ],
    "links": [VECTOR, NA_, V_CS50_1],
}

L3 = {
    "title": "Arithmetic, Comparison and Logical Operators",
    "minutes": 40,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- use R's arithmetic operators, including integer division and modulo,
- predict the order in which operators are applied,
- round numbers with `round()`, `signif()`, `ceiling()`, `floor()` and `trunc()`,
- combine conditions with logical operators and `any()`, `all()` and `%in%`.

## Arithmetic operators

| Operator | Meaning | Example | Result |
|----------|---------|---------|--------|
| `+` `-` | add, subtract | `7 - 2` | 5 |
| `*` `/` | multiply, divide | `7 / 2` | 3.5 |
| `^` | power | `2^10` | 1024 |
| `%/%` | integer division | `17 %/% 5` | 3 |
| `%%` | remainder (modulo) | `17 %% 5` | 2 |

`/` always returns a double, even for `6 / 3`. `%/%` and `%%` are useful for splitting quantities: 135 minutes is `135 %/% 60` hours and `135 %% 60` minutes. With negative numbers R rounds integer division *down*, so `-7 %/% 3` is -3 and `-7 %% 3` is 2 (the remainder always has the sign of the divisor).

## Operator precedence

From highest to lowest, the operators you use most often are:

1. `^` (right to left: `2^3^2` is `2^9` = 512)
2. unary minus: `-2^2` is `-(2^2)` = -4
3. `:` (sequence)
4. `%%`, `%/%`, `%in%` and other `%...%` operators
5. `*` and `/`
6. `+` and `-`
7. comparisons `<`, `>`, `<=`, `>=`, `==`, `!=`
8. `!`
9. `&` and `&&`
10. `|` and `||`
11. assignment `<-`

When in doubt, use parentheses; they cost nothing and make intent clear.

## Rounding

| Function | `x = 2.567` | `x = -2.5` |
|----------|-------------|-----------|
| `round(x, 2)` | 2.57 | -2.5 |
| `round(x)` | 3 | -2 |
| `signif(x, 2)` | 2.6 | -2.5 |
| `ceiling(x)` | 3 | -2 |
| `floor(x)` | 2 | -3 |
| `trunc(x)` | 2 | -2 |

`round()` follows the IEC 60559 rule of rounding an exact half to the **even** digit: `round(2.5)` is 2 and `round(3.5)` is 4. This avoids a systematic upward bias when many values are rounded.

## Comparison operators

`==`, `!=`, `<`, `>`, `<=` and `>=` return `TRUE` or `FALSE` (or `NA` if a value is missing). Do not confuse `==` (test) with `=` or `<-` (assign). Strings compare alphabetically, using the current locale's sort order.

## Logical operators

| Operator | Meaning |
|----------|---------|
| `!x` | not |
| `x & y` | and, element by element |
| `x | y` | or, element by element |
| `xor(x, y)` | exactly one is true |
| `x && y`, `x || y` | and/or for a **single** value; the right side is evaluated only if needed |
| `any(x)`, `all(x)` | is at least one / every element `TRUE`? |
| `a %in% b` | is each element of `a` found in `b`? |

Use `&&` and `||` inside `if (...)` conditions, where exactly one `TRUE` or `FALSE` is needed. Since R 4.3, `&&` and `||` give an **error** if either side has more than one element. Use `&` and `|` to compare whole vectors.

## Common mistakes

- **`=` instead of `==` in a test.** `if (x = 5)` is an error in R; write `if (x == 5)`.
- **Expecting `round(0.5)` to be 1.** It is 0 (round half to even).
- **Using `&&` on vectors.** It fails in R 4.3+; use `&` or wrap with `any()`/`all()`.
- **Forgetting precedence of unary minus.** `-2^2` is -4. Write `(-2)^2` for 4.
""",
    "code": [
        {
            "name": "Arithmetic operators and precedence",
            "source": r"""
a <- 17
b <- 5
cat("a + b   =", a + b, "\n")
cat("a / b   =", a / b, "\n")
cat("a ^ 2   =", a^2, "\n")
cat("a %/% b =", a %/% b, "\n")
cat("a %% b  =", a %% b, "\n")
cat("-7 %/% 3 =", -7 %/% 3, " and -7 %% 3 =", -7 %% 3, "\n")
cat("-2^2 =", -2^2, " (-2)^2 =", (-2)^2, " 2^3^2 =", 2^3^2, "\n")

minutes <- 135
cat(minutes, "minutes is", minutes %/% 60, "h", minutes %% 60, "min\n")
""",
            "output": """a + b   = 22
a / b   = 3.4
a ^ 2   = 289
a %/% b = 3
a %% b  = 2
-7 %/% 3 = -3  and -7 %% 3 = 2
-2^2 = -4  (-2)^2 = 4  2^3^2 = 512
135 minutes is 2 h 15 min""",
            "explain": r"""
- `%/%` keeps only the whole part of the division and `%%` the remainder: 17 = 3 x 5 + 2.
- With a negative number, integer division rounds down (-7 / 3 = -2.33, down to -3) and the remainder is 2 because -3 x 3 + 2 = -7.
- `cat()` puts a space between every argument, which is why there are two spaces before `and`: one ends the string, the other is the separator.
- `^` binds more tightly than unary minus and is evaluated right to left.
""",
        },
        {
            "name": "Rounding functions",
            "source": r"""
x <- c(2.5, 3.5, -1.5, 2.567)
print(round(x))
print(round(2.567, 2))
print(signif(123456, 2))
print(c(ceiling(2.1), floor(-2.1), trunc(-2.7)))
""",
            "output": """[1]  2  4 -2  3
[1] 2.57
[1] 120000
[1]  3 -3 -2""",
            "explain": r"""
- `round()` works on every element of the vector at once. Halves go to the even neighbour: 2.5 to 2, 3.5 to 4, -1.5 to -2; 2.567 rounds to 3.
- The printed numbers are right-aligned to a common width, so positive values get a leading space.
- `signif(123456, 2)` keeps two significant digits.
- `ceiling()` rounds up, `floor()` down, `trunc()` toward zero.
""",
        },
        {
            "name": "Comparison and logical operators",
            "source": r"""
age <- 20
has_id <- TRUE
print(age >= 18 & has_id)
print(age < 13 | age > 65)
print(!has_id)
print(xor(TRUE, FALSE))

v <- c(3, 8, 12)
print(v > 5)
print(sum(v > 5))
print(any(v > 10))
print(all(v > 1))
print(c(5, 8) %in% v)
""",
            "output": """[1] TRUE
[1] FALSE
[1] FALSE
[1] TRUE
[1] FALSE  TRUE  TRUE
[1] 2
[1] TRUE
[1] TRUE
[1] FALSE  TRUE""",
            "explain": r"""
- `age >= 18 & has_id` is `TRUE & TRUE`.
- `v > 5` compares each element and returns a logical vector; `sum()` counts the `TRUE` values because `TRUE` is 1.
- `any()` and `all()` reduce a logical vector to a single answer.
- `%in%` asks, for each element on the left, whether it occurs on the right: 5 does not, 8 does.
""",
        },
    ],
    "links": [ARITH, LOGIC],
}

PRACTICE = {
    "title": "Practice: Variables, Types and Operators",
    "minutes": 45,
    "body": r"""
## Learning objectives

- Apply variables, types and operators to small calculations.
- Diagnose type errors and fix them.

## Exercises

### Exercise 1 (beginner): body mass index
Store a weight of 68 kg and a height of 1.72 m. Compute BMI = weight / height squared and print it with one decimal.

### Exercise 2 (beginner): type detective
Predict `class()` of `7`, `7L`, `"7"`, `7 > 3` and `c(1, "a")`, then check with a script.

### Exercise 3 (intermediate): time conversion
Convert 10,000 seconds to hours, minutes and seconds using `%/%` and `%%`, and print `2 h 46 min 40 s`.

### Exercise 4 (intermediate, debugging)
The script below is meant to add a delivery fee to an order total read from a form, but stops with `non-numeric argument to binary operator`. Explain why and fix it.

```r
order_total <- "249.90"
fee <- 30
cat("To pay:", order_total + fee, "\n")
```

### Exercise 5 (advanced): leap years
A year is a leap year if it is divisible by 4, except years divisible by 100, unless they are also divisible by 400. Using only operators (no `if`), compute a logical vector for the years 1900, 2000, 2024 and 2026.

### Real-world scenario: discount eligibility
A shop gives a discount when the customer is a member **and** spends at least 500, or when the purchase happens during a sale. For three customers with spending 650, 420 and 300, membership `TRUE`, `TRUE`, `FALSE` and sale status `FALSE`, `FALSE`, `TRUE`, print who is eligible.

## Hints and short answers

- Exercise 2: `numeric`, `integer`, `character`, `logical`, `character` (mixing a number and a string promotes everything to character).
- Exercise 4: `order_total` is a character string. Convert it with `as.numeric(order_total)`.
- Exercise 5: combine `%%` tests with `&`, `|` and `!`.
""",
    "code": [
        {
            "name": "Exercise 1 solution: BMI",
            "source": r"""
weight_kg <- 68
height_m <- 1.72
bmi <- weight_kg / height_m^2
cat(sprintf("BMI: %.1f\n", bmi))
""",
            "output": "BMI: 23.0",
            "explain": "68 / 1.72^2 = 68 / 2.9584 = 22.985..., which rounds to 23.0 with one decimal. Precedence makes `height_m^2` happen before the division.",
        },
        {
            "name": "Exercise 3 solution: seconds to h/min/s",
            "source": r"""
total <- 10000
hours <- total %/% 3600
minutes <- (total %% 3600) %/% 60
seconds <- total %% 60
cat(hours, "h", minutes, "min", seconds, "s\n")
""",
            "output": "2 h 46 min 40 s",
            "explain": "10000 %/% 3600 = 2 hours, leaving 10000 %% 3600 = 2800 seconds; 2800 %/% 60 = 46 minutes; 10000 %% 60 = 40 seconds.",
        },
        {
            "name": "Exercise 4 solution: converting text before arithmetic",
            "source": r"""
order_total <- "249.90"
fee <- 30
to_pay <- as.numeric(order_total) + fee
cat(sprintf("To pay: %.2f\n", to_pay))
""",
            "output": "To pay: 279.90",
            "explain": "Values typed into forms or read from text files are strings. `as.numeric()` converts `\"249.90\"` to 249.9, and `sprintf(\"%.2f\")` shows the result with two decimals.",
        },
        {
            "name": "Exercise 5 solution: leap years with operators",
            "source": r"""
years <- c(1900, 2000, 2024, 2026)
leap <- (years %% 4 == 0 & years %% 100 != 0) | years %% 400 == 0
print(leap)
cat("Leap years:", years[leap], "\n")
""",
            "output": """[1] FALSE  TRUE  TRUE FALSE
Leap years: 2000 2024""",
            "explain": r"""
- All tests run element by element on the vector `years`.
- 1900 is divisible by 100 but not by 400, so it is not a leap year; 2000 is divisible by 400.
- `years[leap]` keeps only the elements where `leap` is `TRUE` (logical indexing, covered in module 3).
""",
        },
        {
            "name": "Real-world scenario solution: discount eligibility",
            "source": r"""
spend <- c(650, 420, 300)
member <- c(TRUE, TRUE, FALSE)
sale <- c(FALSE, FALSE, TRUE)
eligible <- (member & spend >= 500) | sale
cat("Eligible:", eligible, "\n")
cat("Number eligible:", sum(eligible), "\n")
""",
            "output": """Eligible: TRUE FALSE TRUE
Number eligible: 2""",
            "explain": "Customer 1 is a member spending 650; customer 2 is a member but spends only 420; customer 3 is not a member but buys during the sale. `cat()` prints logical values without the padding that `print()` adds.",
        },
    ],
}

QUIZ = {
    "title": "Quiz: Variables, Types and Operators",
    "minutes": 20,
    "body": "## Learning objectives\n\n- Check your understanding of variables, data types and operators.\n",
    "quiz": [
        {"type": "mcq", "q": "What is `typeof(10)`?", "options": ["integer", "double", "numeric", "number"], "answer": 1,
         "explain": "Numbers without the `L` suffix are stored as doubles. `class(10)` would be `numeric`."},
        {"type": "output", "q": "What does this print?", "code": "print(17 %% 4)\nprint(17 %/% 4)",
         "answer": "`[1] 1` then `[1] 4`", "explain": "17 = 4 x 4 + 1."},
        {"type": "truefalse", "q": "`0.1 + 0.2 == 0.3` is `TRUE` in R.", "answer": False,
         "explain": "Binary floating point cannot represent these decimals exactly. Use `all.equal()`."},
        {"type": "mcq", "q": "Which name is NOT valid without backticks?",
         "options": ["total_2026", ".hidden", "2026_total", "Total.Sales"], "answer": 2,
         "explain": "A name cannot start with a digit."},
        {"type": "output", "q": "What is the result?", "code": "print(c(1, \"2\", TRUE))",
         "answer": "`[1] \"1\"    \"2\"    \"TRUE\"`",
         "explain": "Mixing types promotes everything to character, the most flexible type. Strings are printed with quotes, left-aligned to a common width."},
        {"type": "multi", "q": "Which expressions return `TRUE`?",
         "options": ["is.na(NA)", "NA == NA", "is.null(NULL)", "round(2.5) == 3"], "answer": [0, 2],
         "explain": "`NA == NA` is `NA`, and `round(2.5)` is 2 because halves round to the even digit."},
        {"type": "fill", "q": "To convert the string `\"12.5\"` to a number, call `____(\"12.5\")`.", "answer": "`as.numeric`",
         "explain": "`as.numeric()` converts text to a double; invalid text becomes `NA` with a warning."},
        {"type": "debug", "q": "This test is meant to check whether `x` equals 5 but gives an error. Fix it.",
         "code": "x <- 5\nif (x = 5) print(\"five\")", "answer": "Use `==`: `if (x == 5) print(\"five\")`.",
         "explain": "`=` assigns (or names arguments); `==` compares."},
        {"type": "output", "q": "What does this print?", "code": "print(-2^2)", "answer": "`[1] -4`",
         "explain": "`^` has higher precedence than unary minus, so it is `-(2^2)`."},
        {"type": "short", "q": "Why does `sum(c(4, 9, 15) > 5)` return 2?",
         "answer": "The comparison gives `FALSE TRUE TRUE`, and `sum()` counts `TRUE` as 1 and `FALSE` as 0.",
         "explain": "Summing a logical vector is the idiomatic way to count matches in R."},
    ],
}

ASSIGN = {
    "title": "Assignment: Parcel Shipping Calculator",
    "minutes": 60,
    "body": "## Learning objectives\n\n- Combine type conversion, arithmetic, rounding and logical operators in one script.\n",
    "assignment": {
        "title": "Parcel shipping calculator",
        "brief": "A courier charges by weight. Parcel details arrive from a web form as text. Write a script that converts the inputs, computes the price and prints a receipt.",
        "requirements": [
            "Inputs (as strings): weight `\"3.7\"` kg, distance `\"420\"` km, express `\"TRUE\"`.",
            "Convert each input to the correct type with `as.numeric()` / `as.logical()`.",
            "Billable weight is the weight rounded UP to the next whole kilogram (`ceiling()`).",
            "Price = 50 + 18 per billable kg + 0.05 per km; express adds 40 percent.",
            "Print the billable weight, the base price, the express surcharge (0 if not express) and the total with two decimals.",
            "Print whether the parcel is 'heavy' (billable weight of 5 kg or more) as `TRUE`/`FALSE`.",
        ],
        "rubric": [("Correct type conversion", 20), ("Correct billable weight and price", 30),
                   ("Correct express surcharge using a logical value", 15), ("Neatly formatted receipt", 20),
                   ("Readable names and comments", 15)],
        "hints": ["Multiplying by a logical works: `surcharge <- base * 0.40 * express`.",
                  "`ceiling(3.7)` is 4."],
        "solution": {
            "name": "Parcel shipping calculator",
            "source": r"""
# Raw inputs arrive as text
weight_txt <- "3.7"
distance_txt <- "420"
express_txt <- "TRUE"

weight <- as.numeric(weight_txt)
distance <- as.numeric(distance_txt)
express <- as.logical(express_txt)

billable_kg <- ceiling(weight)                    # whole kilograms, rounded up
base_price <- 50 + 18 * billable_kg + 0.05 * distance
surcharge <- base_price * 0.40 * express          # TRUE counts as 1, FALSE as 0
total <- base_price + surcharge

cat(sprintf("Billable weight: %d kg\n", billable_kg))
cat(sprintf("Base price:      %8.2f\n", base_price))
cat(sprintf("Express charge:  %8.2f\n", surcharge))
cat(sprintf("Total:           %8.2f\n", total))
cat("Heavy parcel:", billable_kg >= 5, "\n")
""",
            "output": """Billable weight: 4 kg
Base price:        143.00
Express charge:     57.20
Total:             200.20
Heavy parcel: FALSE""",
            "explain": "Billable weight is 4 kg; base price = 50 + 72 + 21 = 143; express surcharge 40 percent = 57.20; total 200.20. Multiplying by the logical `express` switches the surcharge on or off without an `if`.",
        },
    },
}

MODULE = {
    "title": "Variables, Data Types and Operators",
    "description": "Storing values, R's atomic types, conversion, special values and the operators used in every calculation.",
    "sections": [
        {"title": "Concepts", "description": "Variables, types and operators.", "lessons": [L1, L2, L3]},
        {"title": "Practice", "description": "Exercises with worked solutions.", "lessons": [PRACTICE]},
        {"title": "Assessment", "description": "Quiz and assignment.", "lessons": [QUIZ, ASSIGN]},
    ],
}
