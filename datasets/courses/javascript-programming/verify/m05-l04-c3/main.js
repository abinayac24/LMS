const text = "the cat and the hat and the bat";
const counts = text.split(" ").reduce((acc, w) => {
  acc[w] = (acc[w] ?? 0) + 1;
  return acc;
}, {});
const ranked = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
for (const [word, n] of ranked) {
  console.log(word, n);
}
