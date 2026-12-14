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
