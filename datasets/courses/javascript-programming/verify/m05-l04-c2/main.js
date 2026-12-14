const scores = [78, 92, 64, 88, 92, 55, 71];
const avg = scores.reduce((s, v) => s + v, 0) / scores.length;
console.log("average:", avg.toFixed(1));
console.log("max:", Math.max(...scores), "min:", Math.min(...scores));
console.log("passed:", scores.filter((s) => s >= 60).length);
console.log("sorted:", scores.toSorted((a, b) => b - a).join(" "));
console.log("distinct:", [...new Set(scores)].join(" "));
