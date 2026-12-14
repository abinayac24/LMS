const flourGrams = 250;
const milkLitres = 0.4;
const OZ_PER_GRAM = 0.035274;
const CUPS_PER_LITRE = 4.22675;

console.log(`Flour: ${flourGrams} g = ${(flourGrams * OZ_PER_GRAM).toFixed(1)} oz`);
console.log(`Milk: ${milkLitres} l = ${(milkLitres * CUPS_PER_LITRE).toFixed(1)} cups`);
