const grid = [
  [3, 8, 1],
  [9, 2, 7],
  [4, 6, 5],
];
const rowSums = grid.map((row) => row.reduce((s, v) => s + v, 0));
const colSums = grid[0].map((_, c) => grid.reduce((s, row) => s + row[c], 0));
const transposed = grid[0].map((_, c) => grid.map((row) => row[c]));
console.log("row sums:", rowSums);
console.log("col sums:", colSums);
for (const row of transposed) {
  console.log(row.join(" "));
}
const bad = Array(2).fill([]);
bad[0].push("x");
const good = Array.from({ length: 2 }, () => []);
good[0].push("x");
console.log(bad, good);
