from h import C, L, Q, S, M, links

L1 = L("Conditionals: if, else and switch", 35, r"""
## Learning objectives

By the end of this lesson you will be able to:

- branch with `if`, `else if` and `else`,
- write conditions that combine comparisons with `&&`, `||` and `!`,
- use `switch` for many fixed cases, including fall-through,
- use guard clauses and the ternary operator to keep code flat.

## `if` and `else`

```js
if (condition) {
  // runs when condition is truthy
} else if (otherCondition) {
  // runs when the first was falsy and this one is truthy
} else {
  // runs when none matched
}
```

The condition is converted to a boolean with the truthiness rules from module 2. Only the first matching branch
runs; the rest are skipped. Always use braces, even for a single statement: a second line added later without braces
is a classic bug.

## Ordering conditions

When ranges overlap, order matters. Checking `score >= 50` before `score >= 90` would give every high score the
lower grade. Write range checks from the most specific (or highest) to the least.

## Combining conditions

- `age >= 18 && hasTicket`: both must be true.
- `isAdmin || isOwner`: at least one.
- `!isBlocked`: negation.
- `x >= 1 && x <= 10` checks a range. Note that `1 <= x <= 10` does **not** work in JavaScript: it compares a boolean
  with 10.

## Guard clauses

Instead of deep nesting, handle the exceptional cases first and leave early (with `return` in a function, `continue`
in a loop). The main logic then stays at the left margin. You will see this style throughout the course.

## `switch`

`switch` compares one value against many cases with **strict equality** (`===`):

```js
switch (day) {
  case "sat":
  case "sun":
    console.log("weekend");
    break;
  case "mon":
    console.log("start of the week");
    break;
  default:
    console.log("weekday");
}
```

- Execution starts at the first matching `case` and continues **until a `break`** (or the end). Leaving out `break`
  on purpose groups cases ("sat" and "sun" above); leaving it out by accident runs the next case too.
- `default` runs when nothing matched.
- Because the comparison is `===`, `switch ("1")` does not match `case 1`.

Use `switch` for a single value with many discrete options; use `if` for ranges and mixed conditions. For pure
value-to-value mappings, an object lookup (module 6) is often even clearer.

## The ternary operator

`cond ? a : b` chooses between two values. Use it for short choices inside an expression; nested ternaries quickly
become unreadable, so switch to `if` when there are more than two outcomes (or format them one per line).

## Common mistakes

- **`if (x = 5)`** assigns instead of compares.
- **Forgetting `break`** in a `switch`.
- **Wrong order of range checks**, so a later branch is unreachable.
- **`if (list)` to test for an empty array.** An empty array is truthy; test `list.length === 0`.
""", code=[
    C("Grade calculator with else if", r"""
const scores = [95, 82, 74, 61, 40];
for (const score of scores) {
  let grade;
  if (score >= 90) {
    grade = "A";
  } else if (score >= 80) {
    grade = "B";
  } else if (score >= 70) {
    grade = "C";
  } else if (score >= 60) {
    grade = "D";
  } else {
    grade = "F";
  }
  const status = grade === "F" ? "retake" : "pass";
  console.log(`${score}: ${grade} (${status})`);
}
""", r"""
95: A (pass)
82: B (pass)
74: C (pass)
61: D (pass)
40: F (retake)
""", r"""
- The checks run from the highest threshold down, so each score lands in exactly one branch.
- `let grade;` is declared without a value and assigned in whichever branch runs.
- The ternary picks a status string from the grade.
"""),
    C("switch with grouped cases and default", r"""
function describe(day) {
  switch (day) {
    case "sat":
    case "sun":
      return "weekend";
    case "fri":
      return "almost weekend";
    case "mon":
    case "tue":
    case "wed":
    case "thu":
      return "weekday";
    default:
      return "unknown day";
  }
}
for (const d of ["mon", "fri", "sun", "xyz"]) {
  console.log(d, "->", describe(d));
}
let code = "1";
switch (code) {
  case 1:
    console.log("matched the number 1");
    break;
  default:
    console.log("no match: switch uses ===");
}
""", r"""
mon -> weekday
fri -> almost weekend
sun -> weekend
xyz -> unknown day
no match: switch uses ===
""", r"""
- Inside a function, `return` leaves both the `switch` and the function, so no `break` is needed.
- "sat" and "sun" share one body by falling through.
- The string `"1"` is not strictly equal to the number `1`, so `default` runs.
"""),
    C("Guard clauses for a ticket check", r"""
function canEnter(person) {
  if (!person) {
    return "no person given";
  }
  if (person.age < 12) {
    return `${person.name}: must be accompanied`;
  }
  if (!person.hasTicket) {
    return `${person.name}: please buy a ticket`;
  }
  return `${person.name}: welcome`;
}
console.log(canEnter({ name: "Mia", age: 10, hasTicket: true }));
console.log(canEnter({ name: "Leo", age: 30, hasTicket: false }));
console.log(canEnter({ name: "Ada", age: 25, hasTicket: true }));
console.log(canEnter(null));
""", r"""
Mia: must be accompanied
Leo: please buy a ticket
Ada: welcome
no person given
""", r"""
- Each rejection is handled first and returns immediately; the happy path is the last line.
- Objects such as `{ name: "Mia", age: 10 }` are introduced properly in module 6; here they just group fields.
"""),
], links=links("control"))

L2 = L("Loops: for, while and do...while", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- repeat work with `for`, `while` and `do...while`,
- choose the right loop for counted and conditional repetition,
- control loops with `break`, `continue` and labels,
- avoid infinite loops and off-by-one errors.

## The counting `for` loop

```js
for (let i = 0; i < 5; i++) {
  console.log(i);
}
```

The header has three parts separated by semicolons:

1. **initialisation**, run once: `let i = 0`,
2. **condition**, checked before every iteration: `i < 5`,
3. **update**, run after every iteration: `i++`.

Because `i` is declared with `let` in the header, each iteration gets its own copy and `i` does not exist after the
loop. Counting from 0 with `<` is the convention for indexes: it runs exactly `n` times.

## `while`

`while (condition) { ... }` repeats as long as the condition is truthy. Use it when you do not know the number of
iterations in advance: reading until input ends, retrying until success, halving until a value is small.

## `do...while`

The body runs once **before** the condition is checked, so it always runs at least once. Useful for menus and
"try, then check" logic.

## `break` and `continue`

- `break` leaves the loop immediately.
- `continue` skips the rest of this iteration and goes to the next one (in a `for` loop, the update still runs).

In nested loops `break` only leaves the inner loop. A **label** (`outer:` before a loop) lets you write
`break outer;` to leave both. Labels are rare; often a function with `return` is clearer.

## Infinite loops

If the condition never becomes false, the loop never ends and the program hangs (press Ctrl+C in the terminal).
Check that something in the body moves towards ending the loop. `while (true)` with a `break` inside is legitimate,
but make sure the break is reachable.

## Off-by-one errors

The most common loop bug is running one time too many or too few. Ask: what is the first value, what is the last
value, and is the comparison `<` or `<=`? Testing the smallest cases (0 and 1 items) by hand catches most of these.

## Common mistakes

- **`for (let i = 0; i <= arr.length; i++)`** reads one element past the end (`undefined`).
- **Modifying the loop variable inside the body** as well as in the header.
- **Forgetting to update the variable in a `while` loop.**
- **Using `var` in the header**, so the variable leaks out of the loop.
""", code=[
    C("Counting, summing and a multiplication row", r"""
let sum = 0;
for (let i = 1; i <= 10; i++) {
  sum += i;
}
console.log("Sum 1..10 =", sum);

let row = "";
for (let i = 1; i <= 5; i++) {
  row += String(7 * i).padStart(4);
}
console.log("7 times:" + row);

for (let i = 10; i > 0; i -= 3) {
  console.log("countdown", i);
}
""", r"""
Sum 1..10 = 55
7 times:   7  14  21  28  35
countdown 10
countdown 7
countdown 4
countdown 1
""", r"""
- `i <= 10` includes 10 because we want the numbers 1 to 10.
- `padStart(4)` right-aligns each product in four characters.
- The update can be any expression: `i -= 3` counts down in steps of three.
"""),
    C("while, do...while and digit processing", r"""
let n = 9045;
let digits = 0;
let digitSum = 0;
while (n > 0) {
  digitSum += n % 10;
  n = Math.floor(n / 10);
  digits++;
}
console.log(`digits: ${digits}, digit sum: ${digitSum}`);

let balance = 1000;
let years = 0;
while (balance < 2000) {
  balance *= 1.07;
  years++;
}
console.log(`doubles after ${years} years: ${balance.toFixed(2)}`);

let attempts = 0;
do {
  attempts++;
  console.log("attempt", attempts);
} while (attempts < 0);
""", r"""
digits: 4, digit sum: 18
doubles after 11 years: 2104.85
attempt 1
""", r"""
- `n % 10` is the last digit; dividing by 10 and flooring removes it. 9 + 0 + 4 + 5 = 18.
- The second loop does not know in advance how many years are needed, so `while` fits.
- The `do...while` body runs once even though `attempts < 0` is false from the start.
"""),
    C("break, continue and a labelled break", r"""
for (let i = 1; i <= 10; i++) {
  if (i % 3 === 0) {
    continue;
  }
  if (i > 7) {
    break;
  }
  console.log("i =", i);
}

let found = null;
outer: for (let r = 0; r < 3; r++) {
  for (let c = 0; c < 3; c++) {
    if (r * c === 2) {
      found = `row ${r}, col ${c}`;
      break outer;
    }
  }
}
console.log("first product of 2 at", found);
""", r"""
i = 1
i = 2
i = 4
i = 5
i = 7
first product of 2 at row 1, col 2
""", r"""
- Multiples of 3 are skipped with `continue`; at `i = 8` the `break` ends the loop.
- `break outer` leaves both loops as soon as the first matching cell is found.
"""),
], links=links("loops"))

L3 = L("Iterating Collections with for...of and for...in", 30, r"""
## Learning objectives

By the end of this lesson you will be able to:

- loop over arrays and strings with `for...of`,
- get indexes with `entries()`,
- loop over object keys with `for...in` and know when not to use it,
- build simple text patterns with nested loops.

## `for...of`

`for (const item of iterable)` visits each **value** of an iterable: arrays, strings, Maps, Sets and more. It is the
clearest loop when you do not need the index. Use `const` because each iteration gets a fresh binding.

To get the index as well, iterate over `array.entries()`, which yields `[index, value]` pairs that you can
destructure: `for (const [i, value] of list.entries())`.

Strings are iterable by character (strictly, by Unicode code point, so emoji are not split).

## `for...in`

`for (const key in object)` visits the **keys** (property names) of an object, as strings. It is meant for plain
objects. Avoid it for arrays: the keys are strings (`"0"`, `"1"`), and it also visits inherited enumerable
properties. For objects, `Object.keys`, `Object.values` and `Object.entries` (module 6) with `for...of` are usually
preferred.

| Loop | Visits | Use for |
|---|---|---|
| `for (let i = 0; ...)` | numbers you control | indexes, steps, counting |
| `for...of` | values of an iterable | arrays, strings, Map, Set |
| `for...in` | keys of an object (strings) | plain objects (rarely) |
| `while` | until a condition fails | unknown repetition count |

## Nested loops

A loop inside a loop runs the inner loop completely for each outer iteration. With an outer loop of `n` and inner
loop of `m` iterations, the body runs `n * m` times. Nested loops are natural for grids, tables and comparing every
pair of items.

## Common mistakes

- **Using `for...in` on an array** and getting string indexes.
- **`for (item of list)` without `const`**, which creates an undeclared global (an error in strict mode).
- **Changing an array's length while looping over it** with `for...of`; build a new array instead.
""", code=[
    C("for...of over arrays and strings", r"""
const fruits = ["apple", "banana", "cherry"];
for (const fruit of fruits) {
  console.log(fruit.toUpperCase());
}
for (const [index, fruit] of fruits.entries()) {
  console.log(`${index + 1}. ${fruit}`);
}
let vowels = 0;
for (const ch of "JavaScript loops") {
  if ("aeiou".includes(ch.toLowerCase())) {
    vowels++;
  }
}
console.log("vowels:", vowels);
""", r"""
APPLE
BANANA
CHERRY
1. apple
2. banana
3. cherry
vowels: 5
""", r"""
- `entries()` yields `[index, value]` pairs; `[index, fruit]` unpacks each pair.
- `"aeiou".includes(ch)` tests whether the character is a vowel: a, a, i, o, o.
"""),
    C("for...in on an object versus an array", r"""
const stock = { pens: 12, pads: 0, clips: 40 };
for (const item in stock) {
  console.log(item, stock[item]);
}
const arr = [10, 20];
for (const k in arr) {
  console.log(k, typeof k);
}
""", r"""
pens 12
pads 0
clips 40
0 string
1 string
""", r"""
- `stock[item]` reads the property whose name is in `item`.
- For an array, `for...in` gives the indexes as strings, a reason to prefer `for...of`.
"""),
    C("Nested loops: a right triangle and a times table", r"""
for (let row = 1; row <= 4; row++) {
  let line = "";
  for (let col = 1; col <= row; col++) {
    line += "*";
  }
  console.log(line);
}
for (let r = 1; r <= 3; r++) {
  let line = "";
  for (let c = 1; c <= 4; c++) {
    line += String(r * c).padStart(3);
  }
  console.log(line);
}
""", r"""
*
**
***
****
  1  2  3  4
  2  4  6  8
  3  6  9 12
""", r"""
- The inner loop of the triangle runs `row` times, so each line is one star longer.
- The table's inner loop builds one row of products, padded to 3 characters each.
"""),
], links=links("loops", "control"))

PRACTICE = L("Practice: Control Flow", 50, r"""
## Learning objectives

- practise branching and looping on realistic small problems,
- find and fix loop bugs.

## Exercise 1 (beginner): FizzBuzz

Print the numbers 1 to 15, but `Fizz` for multiples of 3, `Buzz` for multiples of 5 and `FizzBuzz` for multiples of
both. Hint: test the combined case first.

## Exercise 2 (beginner): Leap years

A year is a leap year if it is divisible by 4, except century years, which must be divisible by 400. Print whether
1900, 2000, 2024 and 2026 are leap years.

## Exercise 3 (intermediate): Prime numbers

Print every prime below 30 on one line. A number `n > 1` is prime if no number from 2 to `Math.sqrt(n)` divides it.

## Exercise 4 (debugging): The average that never finishes

```js
const temps = [21, 23, 19, 25];
let total = 0;
let i = 0;
while (i <= temps.length) {
  total += temps[i];
}
console.log(total / temps.length);
```

Two bugs: `i` is never incremented, so the loop never ends; and `<=` would read `temps[4]` (`undefined`), making the
total `NaN`. Use `i < temps.length` and `i++`, or simply `for...of`.

## Exercise 5 (advanced): Real-world scenario, a parking fee

A car park charges: first 30 minutes free, then 2.00 per started hour, maximum 15.00 per day. Parking more than 24
hours is charged per started day at the daily maximum. Compute the fee for 20, 31, 150, 600 and 1500 minutes.
""", code=[
    C("Solution 1: FizzBuzz", r"""
const out = [];
for (let i = 1; i <= 15; i++) {
  if (i % 15 === 0) {
    out.push("FizzBuzz");
  } else if (i % 3 === 0) {
    out.push("Fizz");
  } else if (i % 5 === 0) {
    out.push("Buzz");
  } else {
    out.push(String(i));
  }
}
console.log(out.join(" "));
""", r"""
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
""", r"""
- A number divisible by both 3 and 5 is divisible by 15; testing it first prevents the `Fizz` branch from catching it.
"""),
    C("Solution 2: leap years", r"""
for (const year of [1900, 2000, 2024, 2026]) {
  const leap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
  console.log(year, leap ? "is a leap year" : "is not a leap year");
}
""", r"""
1900 is not a leap year
2000 is a leap year
2024 is a leap year
2026 is not a leap year
""", r"""
- The rule fits in one boolean expression; parentheses make the grouping explicit.
"""),
    C("Solution 3: primes below 30", r"""
const primes = [];
for (let n = 2; n < 30; n++) {
  let isPrime = true;
  for (let d = 2; d <= Math.sqrt(n); d++) {
    if (n % d === 0) {
      isPrime = false;
      break;
    }
  }
  if (isPrime) {
    primes.push(n);
  }
}
console.log(primes.join(", "));
""", r"""
2, 3, 5, 7, 11, 13, 17, 19, 23, 29
""", r"""
- A divisor larger than the square root would pair with one smaller than it, so testing up to `Math.sqrt(n)` is enough.
- `break` stops testing as soon as one divisor is found.
"""),
    C("Solution 4: fixed average", r"""
const temps = [21, 23, 19, 25];
let total = 0;
for (const t of temps) {
  total += t;
}
console.log(total / temps.length);
""", r"""
22
""", r"""
- `for...of` cannot run past the end or forget the increment.
"""),
    C("Solution 5: parking fee", r"""
function parkingFee(minutes) {
  const DAILY_MAX = 15;
  if (minutes <= 30) {
    return 0;
  }
  if (minutes > 24 * 60) {
    return Math.ceil(minutes / (24 * 60)) * DAILY_MAX;
  }
  const fee = Math.ceil(minutes / 60) * 2;
  return Math.min(fee, DAILY_MAX);
}
for (const m of [20, 31, 150, 600, 1500]) {
  console.log(`${String(m).padStart(4)} min: ${parkingFee(m).toFixed(2)}`);
}
""", r"""
  20 min: 0.00
  31 min: 2.00
 150 min: 6.00
 600 min: 15.00
1500 min: 30.00
""", r"""
- `Math.ceil` rounds up, which implements "per started hour".
- 600 minutes = 10 hours = 20.00, capped at 15.00. 1500 minutes is just over one day, so two started days are charged.
"""),
])

QUIZ = L("Quiz: Control Flow", 20, r"""
## Learning objectives

- check your understanding of conditionals and loops.
""", quiz=[
    Q("output", "What does this print?", "`B`", "75 fails the first test and passes `score >= 70`.", code=r"""
const score = 75;
if (score >= 80) console.log("A");
else if (score >= 70) console.log("B");
else console.log("C");
"""),
    Q("mcq", "Which comparison does `switch` use to match cases?", 1, "switch uses strict equality.",
      options=["==", "===", "Object.is only for numbers", "<="]),
    Q("output", "What does this print?", "`two three`", "Without `break`, execution falls through to the next case.", code=r"""
const out = [];
switch (2) {
  case 1: out.push("one");
  case 2: out.push("two");
  case 3: out.push("three");
}
console.log(out.join(" "));
"""),
    Q("truefalse", "A `do...while` loop always executes its body at least once.", True,
      "The condition is tested after the body."),
    Q("multi", "Which loops visit the VALUES of an array?", [0, 2],
      "`for...of` gives values; an index-based `for` reaches values through `arr[i]`. `for...in` gives keys as strings.",
      options=["for...of", "for...in", "for (let i = 0; i < arr.length; i++) with arr[i]", "none of them"]),
    Q("debug", "This loop should print 0, 1, 2 but never stops. Fix it.", "Add `i++` inside the loop (or use a `for` loop).",
      "The loop variable never changes, so `i < 3` stays true.", code=r"""
let i = 0;
while (i < 3) {
  console.log(i);
}
"""),
    Q("fill", "To skip the rest of the current iteration and continue with the next one, use ______.", "`continue`",
      "`break` would leave the loop entirely."),
    Q("output", "How many lines does this print?", "6", "The inner body runs 3 * 2 = 6 times.", code=r"""
for (let a = 0; a < 3; a++) {
  for (let b = 0; b < 2; b++) {
    console.log(a, b);
  }
}
"""),
    Q("short", "Why does `if (1 <= x <= 10)` not test a range in JavaScript?",
      "It evaluates `(1 <= x)` to true/false first and then compares that boolean (1 or 0) with 10, which is always true. Write `x >= 1 && x <= 10`.",
      "Comparison operators are evaluated left to right, two operands at a time."),
])

ASSIGN = L("Assignment: Number Guessing Referee", 50, r"""
## Learning objectives

- combine nested `for...of` loops, multi-branch `if/else` conditionals, and early exits (`break`) in one program,
- enforce attempt limits and out-of-range checks in the correct evaluation order,
- track per-game state cleanly and print a final multi-game summary.

## Design notes and edge cases

Check out-of-range inputs (`guess < 1 || guess > 100`) before comparing against `SECRET` so invalid guesses like `101` are never mislabelled as "too high". Also verify `attempts === MAX_ATTEMPTS` before counting a new guess, and stop the inner loop immediately with `break` as soon as a player guesses `SECRET`.
""", assignment={
    "title": "Number guessing referee",
    "brief": "Write a referee for a guessing game. Instead of reading the keyboard, it receives a fixed list of guesses so that the run is repeatable.",
    "requirements": [
        "The secret number is 37 and the player has at most 7 attempts. Guesses: 50, 25, 37 for game 1; 10, 90, 45, 30, 40, 35, 36 for game 2; 101, 37 for game 3.",
        "For each guess print `Guess N: G -> too high`, `too low` or `correct!`.",
        "Guesses outside 1..100 are reported as `out of range` and still count as an attempt.",
        "Stop a game at the correct guess (use `break`) and print `Solved in N attempts`; if all attempts are used print `Out of attempts. The number was 37`.",
        "At the end print how many games were solved.",
    ],
    "rubric": [("Correct feedback for every guess", 30), ("Out-of-range handling", 15),
               ("Correct stopping with break and attempt limit", 25), ("Summary line", 10),
               ("Readable structure (loops, names, no duplication)", 20)],
    "hints": ["An outer `for...of` over the games, an inner loop over the guesses.",
              "Keep a `solved` flag per game to decide which final message to print."],
    "solution": C("Guessing referee reference solution", r"""
const SECRET = 37;
const MAX_ATTEMPTS = 7;
const games = [
  [50, 25, 37],
  [10, 90, 45, 30, 40, 35, 36],
  [101, 37],
];
let solvedGames = 0;

for (const [g, guesses] of games.entries()) {
  console.log(`Game ${g + 1}`);
  let solved = false;
  let attempts = 0;
  for (const guess of guesses) {
    if (attempts === MAX_ATTEMPTS) {
      break;
    }
    attempts++;
    let verdict;
    if (guess < 1 || guess > 100) {
      verdict = "out of range";
    } else if (guess > SECRET) {
      verdict = "too high";
    } else if (guess < SECRET) {
      verdict = "too low";
    } else {
      verdict = "correct!";
      solved = true;
    }
    console.log(`  Guess ${attempts}: ${guess} -> ${verdict}`);
    if (solved) {
      break;
    }
  }
  if (solved) {
    solvedGames++;
    console.log(`  Solved in ${attempts} attempts`);
  } else {
    console.log(`  Out of attempts. The number was ${SECRET}`);
  }
}
console.log(`Games solved: ${solvedGames} of ${games.length}`);
""", r"""
Game 1
  Guess 1: 50 -> too high
  Guess 2: 25 -> too low
  Guess 3: 37 -> correct!
  Solved in 3 attempts
Game 2
  Guess 1: 10 -> too low
  Guess 2: 90 -> too high
  Guess 3: 45 -> too high
  Guess 4: 30 -> too low
  Guess 5: 40 -> too high
  Guess 6: 35 -> too low
  Guess 7: 36 -> too low
  Out of attempts. The number was 37
Game 3
  Guess 1: 101 -> out of range
  Guess 2: 37 -> correct!
  Solved in 2 attempts
Games solved: 2 of 3
""", r"""
- The attempt limit is checked before counting a new guess, so at most 7 guesses are judged.
- The out-of-range test comes first so that 101 is not reported as "too high".
"""),
})

MODULE = M("Control Flow: Conditionals and Loops", "Making decisions with if and switch, repeating work with for, while and do...while, and iterating collections.", [
    S("Concepts", "Conditionals, loops and iteration.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
