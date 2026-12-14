const appName = "Tracker";
let counter = 0;

function outer() {
  const outerValue = "outer";
  function inner() {
    const innerValue = "inner";
    counter++;
    return `${appName} / ${outerValue} / ${innerValue} / counter=${counter}`;
  }
  return inner();
}

console.log(outer());
console.log(outer());

function shadow() {
  const appName = "Local";
  return appName;
}
console.log(shadow(), appName);

try {
  console.log(outerValue);
} catch (err) {
  console.log(err.name + ": " + err.message);
}
