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

#### Example: Grade calculator with else if

```js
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
```

Expected output:

```text
95: A (pass)
82: B (pass)
74: C (pass)
61: D (pass)
40: F (retake)
```

- The checks run from the highest threshold down, so each score lands in exactly one branch.
- `let grade;` is declared without a value and assigned in whichever branch runs.
- The ternary picks a status string from the grade.

#### Example: switch with grouped cases and default

```js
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
```

Expected output:

```text
mon -> weekday
fri -> almost weekend
sun -> weekend
xyz -> unknown day
no match: switch uses ===
```

- Inside a function, `return` leaves both the `switch` and the function, so no `break` is needed.
- "sat" and "sun" share one body by falling through.
- The string `"1"` is not strictly equal to the number `1`, so `default` runs.

#### Example: Guard clauses for a ticket check

```js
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
```

Expected output:

```text
Mia: must be accompanied
Leo: please buy a ticket
Ada: welcome
no person given
```

- Each rejection is handled first and returns immediately; the happy path is the last line.
- Objects such as `{ name: "Mia", age: 10 }` are introduced properly in module 6; here they just group fields.
