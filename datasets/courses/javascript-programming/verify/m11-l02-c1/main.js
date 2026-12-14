function computeAverage(scores) {
  if (!Array.isArray(scores)) {
    throw new TypeError("scores must be an array");
  }
  if (scores.length === 0) return null;
  let sum = 0;
  for (const s of scores) {
    if (typeof s !== "number" || Number.isNaN(s)) {
      throw new RangeError(`Invalid score value: ${s}`);
    }
    sum += s;
  }
  return Number((sum / scores.length).toFixed(2));
}

const cohorts = [
  { name: "Cohort A", scores: [80, 90, 85] },
  { name: "Cohort B", scores: [] },
  { name: "Cohort C", scores: [70, "bad"] },
];

for (const c of cohorts) {
  try {
    console.log(c.name, "-> avg:", computeAverage(c.scores));
  } catch (err) {
    console.log(c.name, "-> error:", `${err.name}: ${err.message}`);
  }
}
