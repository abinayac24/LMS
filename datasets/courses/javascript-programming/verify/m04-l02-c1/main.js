const double = (x) => x * 2;
const add = (a, b) => a + b;
const hello = () => "hi";
const toPoint = (x, y) => ({ x, y });
const broken = () => { value: 1 };
const describe = (n) => {
  const kind = n % 2 === 0 ? "even" : "odd";
  return `${n} is ${kind}`;
};
console.log(double(21), add(2, 3), hello());
console.log(toPoint(1, 2));
console.log(broken());
console.log(describe(7));
