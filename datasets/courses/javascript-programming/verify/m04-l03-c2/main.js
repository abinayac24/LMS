let taxRate = 0.2;

function priceWithTaxImpure(price) {
  return price * (1 + taxRate);
}
function priceWithTax(price, rate) {
  return price * (1 + rate);
}
console.log(priceWithTaxImpure(100), priceWithTax(100, 0.2));
taxRate = 0.25;
console.log(priceWithTaxImpure(100), priceWithTax(100, 0.2));

function factorial(n) {
  if (n <= 1) {
    return 1;
  }
  return n * factorial(n - 1);
}
console.log(factorial(5), factorial(10));

function countDown(n) {
  if (n < 0) {
    return [];
  }
  return [n, ...countDown(n - 1)];
}
console.log(countDown(4).join(" "));
