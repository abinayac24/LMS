const tax = 0.08;
const coffee = 2 * 2.8;
const sandwich = 1 * 5.45;
const cookies = 3 * 1.2;
const subtotal = coffee + sandwich + cookies;
const taxAmount = subtotal * tax;

console.log("Coffee".padEnd(10) + "x2".padStart(4) + coffee.toFixed(2).padStart(8));
console.log("Sandwich".padEnd(10) + "x1".padStart(4) + sandwich.toFixed(2).padStart(8));
console.log("Cookie".padEnd(10) + "x3".padStart(4) + cookies.toFixed(2).padStart(8));
console.log("-".repeat(22));
console.log("Subtotal".padEnd(14) + subtotal.toFixed(2).padStart(8));
console.log("Tax 8%".padEnd(14) + taxAmount.toFixed(2).padStart(8));
console.log("Total".padEnd(14) + (subtotal + taxAmount).toFixed(2).padStart(8));
