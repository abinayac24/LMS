function createCounter(start = 0) {
  let count = start;
  return {
    inc: () => ++count,
    dec: () => --count,
    value: () => count,
  };
}

const c1 = createCounter(10);
const c2 = createCounter(0);
console.log("c1:", c1.inc(), c1.inc(), "c2:", c2.inc());

function once(fn) {
  let called = false;
  let result;
  return (...args) => {
    if (!called) {
      called = true;
      result = fn(...args);
    }
    return result;
  };
}
const initDb = once(() => {
  console.log("Connecting DB...");
  return { ready: true };
});
console.log(initDb(), initDb());

function memoize(fn) {
  const cache = new Map();
  return (arg) => {
    if (cache.has(arg)) return cache.get(arg);
    const val = fn(arg);
    cache.set(arg, val);
    return val;
  };
}
const slowSquare = memoize((n) => {
  console.log(`computing ${n}`);
  return n * n;
});
console.log(slowSquare(6), slowSquare(6), slowSquare(7));
