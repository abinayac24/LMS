## Learning objectives

By the end of this practice lesson you will be able to:

- write encapsulated classes using `#private` state, `get`/`set` validation, and `static` factories,
- design clean `extends`/`super` hierarchies and composition-based services,
- spot missing `super()` calls and `#private` inheritance misconceptions.

## Exercise 1 (beginner): Temperature value object

Create a `Temperature` class storing Celsius in `#c`, rejecting values below `-273.15`, with `get fahrenheit()`, `static fromFahrenheit(f)`, and `toString()`.

## Exercise 2 (intermediate): Cart with private items

Build `ShoppingCart` storing `#items` internally, with `add(name, cents, qty = 1)`, `remove(name)`, `get totalCents()`, and a read-only `items()` returning shallow copies so callers cannot mutate internal state.

## Exercise 3 (intermediate): Strategy via composition

Create `ShippingCalculator` taking a pricing strategy `{ cost(weightKg) }` (`StandardShipping`, `ExpressShipping`) and verify changing strategy updates shipping quotes cleanly.

## Exercise 4 (debugging): Missing super()

```js
class Base {
  constructor(id) { this.id = id; }
}
class User extends Base {
  constructor(id, name) {
    this.name = name; // BUG: ReferenceError before super(id)!
    super(id);
  }
}
```

In a derived constructor, `super(...)` creates and initializes `this`, so `super(id)` must come **before** `this.name = name`.

## Exercise 5 (advanced): Real-world scenario, bounded LRU-style Queue

Implement `BoundedQueue` with `#max`, `#items`, `enqueue(val)` (evicting oldest if full and returning evicted item or `null`), `dequeue()`, and `get size()`.

## Self-check challenge

Add a `peek()` getter or method to `BoundedQueue` returning the next element to be dequeued without removing it, and confirm `peek()` returns `null` on an empty queue. Also verify `Temperature` throws `RangeError` when given `-300` and that calling `cart.items()` returns copies that do not mutate the cart's internal `#items` Map when modified. Test `BoundedQueue` with `max = 1` as a boundary case to confirm rapid eviction behaves identically, and check that `ShoppingCart.totalCents` returns `0` when the cart is empty without dividing by zero or returning `NaN`.

#### Example: Solutions 1-3 & 5: Temperature, ShoppingCart, Strategy and BoundedQueue

```js
class Temperature {
  #c;
  constructor(celsius) {
    if (celsius < -273.15) throw new RangeError("Below absolute zero");
    this.#c = celsius;
  }
  get celsius() { return this.#c; }
  get fahrenheit() { return (this.#c * 9) / 5 + 32; }
  static fromFahrenheit(f) { return new Temperature(((f - 32) * 5) / 9); }
}
const t = Temperature.fromFahrenheit(77);
console.log("Ex1:", t.celsius, "C =", t.fahrenheit, "F");

class ShoppingCart {
  #items = new Map();
  add(name, cents, qty = 1) {
    const cur = this.#items.get(name);
    this.#items.set(name, { name, cents, qty: (cur?.qty ?? 0) + qty });
  }
  get totalCents() {
    let total = 0;
    for (const it of this.#items.values()) total += it.cents * it.qty;
    return total;
  }
  items() { return [...this.#items.values()].map((it) => ({ ...it })); }
}
const cart = new ShoppingCart();
cart.add("Notebook", 450, 2);
cart.add("Pen", 150, 3);
console.log("Ex2 total cents:", cart.totalCents, "items:", cart.items().length);

class ShippingCalculator {
  #strategy;
  constructor(strategy) { this.#strategy = strategy; }
  setStrategy(s) { this.#strategy = s; }
  quote(kg) { return this.#strategy.cost(kg); }
}
const std = { cost: (kg) => 5 + kg * 2 };
const exp = { cost: (kg) => 15 + kg * 4 };
const calc = new ShippingCalculator(std);
console.log("Ex3 std:", calc.quote(3), "exp:", (calc.setStrategy(exp), calc.quote(3)));

class BoundedQueue {
  #max; #items = [];
  constructor(max) { this.#max = max; }
  enqueue(v) {
    const evicted = this.#items.length >= this.#max ? this.#items.shift() : null;
    this.#items.push(v);
    return evicted;
  }
  dequeue() { return this.#items.shift() ?? null; }
  get size() { return this.#items.length; }
}
const bq = new BoundedQueue(2);
console.log("Ex5:", bq.enqueue("a"), bq.enqueue("b"), bq.enqueue("c"), bq.dequeue());
```

Expected output:

```text
Ex1: 25 C = 77 F
Ex2 total cents: 1350 items: 2
Ex3 std: 11 exp: 27
Ex5: null null a b
```

- `ShoppingCart.items()` clones each item object so external mutation cannot corrupt `#items`.
- `ShippingCalculator` swaps pricing algorithms at runtime via composition.
