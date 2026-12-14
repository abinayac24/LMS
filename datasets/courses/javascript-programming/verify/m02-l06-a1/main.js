const previousReading = "12450";
const currentReading = "12872";
const SERVICE_CHARGE = 4.5;
const TAX_RATE = 0.05;

const units = Number(currentReading) - Number(previousReading);
const tier1 = Math.min(units, 100);
const tier2 = Math.max(0, Math.min(units - 100, 200));
const tier3 = Math.max(0, units - 300);

const cost1 = tier1 * 0.12;
const cost2 = tier2 * 0.15;
const cost3 = tier3 * 0.2;
const subtotal = cost1 + cost2 + cost3 + SERVICE_CHARGE;
const tax = subtotal * TAX_RATE;

console.log(`Units used: ${units}`);
console.log(`Tier 1: ${tier1} units = ${cost1.toFixed(2)}`);
console.log(`Tier 2: ${tier2} units = ${cost2.toFixed(2)}`);
console.log(`Tier 3: ${tier3} units = ${cost3.toFixed(2)}`);
console.log(`Service charge: ${SERVICE_CHARGE.toFixed(2)}`);
console.log(`Subtotal: ${subtotal.toFixed(2)}`);
console.log(`Tax (5%): ${tax.toFixed(2)}`);
console.log(`Total: ${(subtotal + tax).toFixed(2)}`);
console.log(`Usage level: ${units > 400 ? "high" : "normal"}`);
