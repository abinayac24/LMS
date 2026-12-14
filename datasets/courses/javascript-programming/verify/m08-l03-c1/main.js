// In real multi-file ESM:
//   // pricing.mjs
//   export const TAX = 0.08;
//   export function withTax(price) { return +(price * (1 + TAX)).toFixed(2); }
//   // app.mjs
//   import { TAX, withTax } from "./pricing.mjs";

const pricingModule = (() => {
  const TAX = 0.08; // private unless exported
  function withTax(price) {
    return Number((price * (1 + TAX)).toFixed(2));
  }
  return Object.freeze({ TAX, withTax });
})();

const { TAX, withTax } = pricingModule;
console.log("Tax rate:", TAX);
console.log("Price with tax:", withTax(25));
