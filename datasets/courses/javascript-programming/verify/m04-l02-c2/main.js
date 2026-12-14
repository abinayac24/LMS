function sum(...numbers) {
  let total = 0;
  for (const n of numbers) {
    total += n;
  }
  return total;
}
function describeCall(first, ...others) {
  return `first=${first}, others=${others.length}`;
}
console.log(sum(), sum(5), sum(1, 2, 3, 4));
console.log(describeCall("a", "b", "c"));

function applyTwice(fn, value) {
  return fn(fn(value));
}
console.log(applyTwice((x) => x + 10, 1));
console.log(applyTwice((s) => s + "!", "hey"));

function multiplier(factor) {
  return (x) => x * factor;
}
const triple = multiplier(3);
const half = multiplier(0.5);
console.log(triple(5), half(9));

const operations = { add: (a, b) => a + b, sub: (a, b) => a - b };
for (const name of ["add", "sub"]) {
  console.log(name, operations[name](10, 4));
}
