const isUpper = (ch) => ch >= "A" && ch <= "Z";
const isLower = (ch) => ch >= "a" && ch <= "z";
const isDigit = (ch) => ch >= "0" && ch <= "9";

function hasAny(pw, test) {
  for (const ch of pw) {
    if (test(ch)) return true;
  }
  return false;
}
const hasMinLength = (pw, min = 8) => pw.length >= min;
const hasUpper = (pw) => hasAny(pw, isUpper);
const hasLower = (pw) => hasAny(pw, isLower);
const hasDigit = (pw) => hasAny(pw, isDigit);
const hasSymbol = (pw) => hasAny(pw, (ch) => !isUpper(ch) && !isLower(ch) && !isDigit(ch));

const CHECKS = [hasMinLength, hasUpper, hasLower, hasDigit, hasSymbol];

function score(pw) {
  let passed = 0;
  for (const check of CHECKS) {
    if (check(pw)) passed++;
  }
  return passed;
}
function label(points) {
  if (points <= 2) return "weak";
  if (points <= 4) return "medium";
  return "strong";
}
const mask = (pw) => pw[0] + "*".repeat(pw.length - 1);

for (const pw of ["abc", "password1", "Password1", "Pa$$word2026", "SHORT!1"]) {
  const points = score(pw);
  console.log(`${mask(pw).padEnd(14)} ${points}/5 ${label(points)}`);
}
