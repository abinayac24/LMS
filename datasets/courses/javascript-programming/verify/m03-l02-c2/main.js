let n = 9045;
let digits = 0;
let digitSum = 0;
while (n > 0) {
  digitSum += n % 10;
  n = Math.floor(n / 10);
  digits++;
}
console.log(`digits: ${digits}, digit sum: ${digitSum}`);

let balance = 1000;
let years = 0;
while (balance < 2000) {
  balance *= 1.07;
  years++;
}
console.log(`doubles after ${years} years: ${balance.toFixed(2)}`);

let attempts = 0;
do {
  attempts++;
  console.log("attempt", attempts);
} while (attempts < 0);
