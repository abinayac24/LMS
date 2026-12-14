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
