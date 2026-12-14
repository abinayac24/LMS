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
