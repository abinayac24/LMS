const item = "Notebook";
const price = 3.5;
const quantity = 4;
const total = price * quantity;

console.log(`Item: ${item}`);
console.log(`Quantity: ${quantity}`);
console.log(`Total: ${total.toFixed(2)}`);
console.log(`Paid in full: ${total <= 20}`);
