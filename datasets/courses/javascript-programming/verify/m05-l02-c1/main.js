const prices = [12.5, 3, 47.99, 8, 120];
const withTax = prices.map((p) => Math.round(p * 1.2 * 100) / 100);
const cheap = prices.filter((p) => p < 10);
const total = prices.reduce((sum, p) => sum + p, 0);
console.log(withTax);
console.log(cheap);
console.log(total.toFixed(2));
console.log(prices.some((p) => p > 100), prices.every((p) => p > 0), [].every((p) => p > 0));
console.log(prices.map((p, i) => `${i}:${p}`).join(" | "));
console.log([[1, 2], [3], [4, 5]].flat(), ["a b", "c"].flatMap((s) => s.split(" ")));
try {
  [].reduce((a, b) => a + b);
} catch (err) {
  console.log(err.message);
}
