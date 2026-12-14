## Learning objectives

- combine nested `for...of` loops, multi-branch `if/else` conditionals, and early exits (`break`) in one program,
- enforce attempt limits and out-of-range checks in the correct evaluation order,
- track per-game state cleanly and print a final multi-game summary.

## Design notes and edge cases

Check out-of-range inputs (`guess < 1 || guess > 100`) before comparing against `SECRET` so invalid guesses like `101` are never mislabelled as "too high". Also verify `attempts === MAX_ATTEMPTS` before counting a new guess, and stop the inner loop immediately with `break` as soon as a player guesses `SECRET`.

## Assignment: Number guessing referee

Write a referee for a guessing game. Instead of reading the keyboard, it receives a fixed list of guesses so that the run is repeatable.

### Requirements

1. The secret number is 37 and the player has at most 7 attempts. Guesses: 50, 25, 37 for game 1; 10, 90, 45, 30, 40, 35, 36 for game 2; 101, 37 for game 3.
2. For each guess print `Guess N: G -> too high`, `too low` or `correct!`.
3. Guesses outside 1..100 are reported as `out of range` and still count as an attempt.
4. Stop a game at the correct guess (use `break`) and print `Solved in N attempts`; if all attempts are used print `Out of attempts. The number was 37`.
5. At the end print how many games were solved.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct feedback for every guess | 30 |
| Out-of-range handling | 15 |
| Correct stopping with break and attempt limit | 25 |
| Summary line | 10 |
| Readable structure (loops, names, no duplication) | 20 |

### Hints

- An outer `for...of` over the games, an inner loop over the guesses.
- Keep a `solved` flag per game to decide which final message to print.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Guessing referee reference solution

```js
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
```

Expected output:

```text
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
```

- The attempt limit is checked before counting a new guess, so at most 7 guesses are judged.
- The out-of-range test comes first so that 101 is not reported as "too high".
