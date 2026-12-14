console.log("1. sync start");

setTimeout(() => {
  console.log("4. macrotask (setTimeout 0)");
}, 0);

Promise.resolve()
  .then(() => {
    console.log("3a. microtask 1");
  })
  .then(() => {
    console.log("3b. microtask 2");
  });

console.log("2. sync end");
