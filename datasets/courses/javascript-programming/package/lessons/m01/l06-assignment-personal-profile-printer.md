## Learning objectives

- combine constants, arithmetic and template literals in a complete program,
- use string padding and repetition helpers (`padEnd`, `repeat`) for aligned output,
- produce neatly aligned console output that matches a specification character-for-character.

## Before you begin

Read the requirements and sample output carefully before writing `profile.js`. Store fixed configuration values such as `CURRENT_YEAR` and `COURSE_WEEKS` in uppercase `const` identifiers so there are no magic numbers buried in calculations. Pay close attention to label padding widths (`12` characters) and colons so every row aligns cleanly underneath the top border, and run the script with `node profile.js` to verify your output line by line before moving to Module 2.

## Assignment: Personal profile printer

Write `profile.js` that prints a formatted profile card for a learner, including two calculated values.

### Requirements

1. Store name, city, birth year and weekly study hours in `const` variables.
2. Use a constant `CURRENT_YEAR = 2026` and calculate the age the learner reaches this year.
3. Calculate the total study hours for a 12-week course.
4. Print a box: a top border, one line per field with labels padded to the same width, and a bottom border.
5. Use template literals for every printed line that contains a value.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Program runs without errors | 20 |
| Correct calculations (age and hours) | 25 |
| Uses const and template literals as required | 20 |
| Aligned, readable output | 25 |
| Meaningful names and comments | 10 |

### Hints

- `"Name".padEnd(12)` pads a label to 12 characters.
- `"=".repeat(30)` makes a border.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Profile printer reference solution

```js
// Profile printer: shows a learner's details and two derived values.
const CURRENT_YEAR = 2026;
const COURSE_WEEKS = 12;

const name = "Ravi Kumar";
const city = "Chennai";
const birthYear = 2004;
const hoursPerWeek = 6;

const age = CURRENT_YEAR - birthYear;
const totalHours = hoursPerWeek * COURSE_WEEKS;
const border = "=".repeat(30);

console.log(border);
console.log(`${"Name".padEnd(12)}: ${name}`);
console.log(`${"City".padEnd(12)}: ${city}`);
console.log(`${"Age in 2026".padEnd(12)}: ${age}`);
console.log(`${"Hours/week".padEnd(12)}: ${hoursPerWeek}`);
console.log(`${"Course hours".padEnd(12)}: ${totalHours}`);
console.log(border);
```

Expected output:

```text
==============================
Name        : Ravi Kumar
City        : Chennai
Age in 2026 : 22
Hours/week  : 6
Course hours: 72
==============================
```

- Fixed facts (`CURRENT_YEAR`, `COURSE_WEEKS`) are named constants, so the calculation lines read like sentences.
- Every label is padded to 12 characters, so the colons line up.
