let sum = 0;
for (let i = 1; i <= 10; i++) {
  sum += i;
}
console.log("Sum 1..10 =", sum);

let row = "";
for (let i = 1; i <= 5; i++) {
  row += String(7 * i).padStart(4);
}
console.log("7 times:" + row);

for (let i = 10; i > 0; i -= 3) {
  console.log("countdown", i);
}
