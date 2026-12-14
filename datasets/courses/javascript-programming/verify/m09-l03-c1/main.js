function makeIdGen(prefix) {
  let seq = 0;
  return () => `${prefix}-${++seq}`;
}
const nextUser = makeIdGen("USR");
console.log("Ex1:", nextUser(), nextUser());

const partial = (fn, ...fixed) => (...rest) => fn(...fixed, ...rest);
const addTax = partial((rate, price) => Number((price * (1 + rate)).toFixed(2)), 0.1);
console.log("Ex2:", addTax(50), addTax(120));

const counter = { n: 0, inc() { return ++this.n; } };
const boundInc = counter.inc.bind(counter);
console.log("Ex3:", [boundInc(), boundInc(), boundInc()]);

const fns = [];
for (let i = 0; i < 3; i++) fns.push(() => i);
console.log("Ex4:", fns.map((f) => f()));

function memoWithTTL(fn, ttlMs, nowFn) {
  const cache = new Map();
  return (key) => {
    const now = nowFn();
    const hit = cache.get(key);
    if (hit && now - hit.at < ttlMs) return hit.value;
    const value = fn(key);
    cache.set(key, { value, at: now });
    return value;
  };
}
let clock = 1000;
const fetchRate = memoWithTTL((cur) => `${cur}@${clock}`, 500, () => clock);
console.log("Ex5 t=1000:", fetchRate("EUR"));
clock = 1200;
console.log("Ex5 t=1200 (cached):", fetchRate("EUR"));
clock = 1600;
console.log("Ex5 t=1600 (expired):", fetchRate("EUR"));
