console.log(square(4));

function square(x) {
  return x * x;
}

const cube = function (x) {
  return x * x * x;
};

function greet(name = "guest", greeting = "Hello") {
  return `${greeting}, ${name}!`;
}

function noReturn() {
  const unused = 1;
}

console.log(cube(3));
console.log(greet("Lena"));
console.log(greet());
console.log(greet(undefined, "Hi"));
console.log(greet(null));
console.log(noReturn());
console.log(square(2, 99, 100));
console.log(typeof square);
