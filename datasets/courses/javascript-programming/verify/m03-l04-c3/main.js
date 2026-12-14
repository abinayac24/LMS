const primes = [];
for (let n = 2; n < 30; n++) {
  let isPrime = true;
  for (let d = 2; d <= Math.sqrt(n); d++) {
    if (n % d === 0) {
      isPrime = false;
      break;
    }
  }
  if (isPrime) {
    primes.push(n);
  }
}
console.log(primes.join(", "));
