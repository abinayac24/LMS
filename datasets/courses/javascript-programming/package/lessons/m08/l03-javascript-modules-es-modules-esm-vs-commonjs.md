## Learning objectives

By the end of this lesson you will be able to:

- organize code across files using ES module `export` / `import` syntax,
- contrast named exports with default exports and namespace imports,
- explain the differences between browser/standard ES Modules (`.mjs` or `"type": "module"`) and legacy Node CommonJS (`require`/`module.exports`).

## Splitting programs into modules

In modern JavaScript, every file can be its own module with private top-level scope — variables declared inside one module never leak onto the global object. You expose public functions or constants explicitly:

- **Named exports** (`export function add(a, b) { ... }`, imported with `import { add } from "./math.js";`): allow multiple exports per file and enforce exact names (with optional `as` aliasing).
- **Default export** (`export default class Client { ... }`, imported with `import Client from "./client.js";`): one primary export per file. Prefer named exports for libraries so refactoring and auto-imports stay consistent.

## ES Modules vs CommonJS in Node.js

Node.js historically used **CommonJS** (`const fs = require("fs"); module.exports = ...`), which loads synchronously. Today, both browsers and Node.js standardize on **ES Modules** (`import`/`export`), enabled by using `.mjs` extensions or setting `"type": "module"` in `package.json`. Built-in Node modules use the `node:` prefix (`import fs from "node:fs/promises";`) so they can never be confused with npm packages.

## Common mistakes

- Omitting the `.js` file extension in relative ESM imports (`import { x } from "./utils"` fails in Node ESM and browsers; write `"./utils.js"`).
- Mixing `require()` and `import` syntax in the same `.mjs` file (in ESM files, use `import` or `createRequire` if interoperating with legacy packages).

#### Example: Simulated module boundary pattern and dynamic export inspection

```js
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
```

Expected output:

```text
Tax rate: 0.08
Price with tax: 27
```

- `Object.freeze({ TAX, withTax })` mirrors how an ES module namespace object exposes read-only live bindings while keeping internal helpers private.

#### Example: ES Module import/export syntax reference (multi-file)

```js
// math.mjs
export const PI = 3.14159;
export function circleArea(r) {
  return PI * r * r;
}
export default function describe() {
  return "Geometry helpers";
}

// main.mjs
import describe, { PI, circleArea as area } from "./math.mjs";
console.log(describe(), PI, area(2));
```

- Multi-file ESM layout; run with `node main.mjs` when `math.mjs` and `main.mjs` sit side-by-side.
