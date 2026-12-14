## Learning objectives

By the end of this lesson you will be able to:

- extend a base class using `extends`, call `super(...)` in constructors, and override methods cleanly,
- use `instanceof` appropriately and understand why subclass constructors must call `super()` before touching `this`,
- prefer composition (`has-a` with injected collaborators) over deep inheritance hierarchies.

## Subclassing with `extends` and `super`

When a subclass genuinely represents a specialized kind of a base type (for example, `ValidationError extends Error` or `Circle extends Shape`), `extends` chains `SubClass.prototype` to `BaseClass.prototype`. Inside a derived `constructor`, you **must** call `super(...)` before accessing `this`, and inside overridden methods you can call `super.method(...)` to reuse parent logic.

## Prefer composition over deep inheritance

Deep 4-level class trees (`Animal -> Mammal -> Pet -> Dog`) become rigid quickly when requirements cross boundaries (e.g., a `RobotDog` that barks without eating). Instead, assemble small focused collaborators via constructor injection:

```js
class OrderService {
  #notifier;
  constructor(notifier) { this.#notifier = notifier; }
}
```

Any object providing `.send(msg)` works — making testing with a fake in-memory notifier trivial!

## Common mistakes

- Forgetting `super()` in a subclass constructor that defines its own `constructor`, causing `ReferenceError: Must call super constructor in derived class before accessing 'this'`.
- Expecting `SubClass` to access `BaseClass`'s `#private` fields — `#private` fields belong strictly to the declaring class; expose `protected`-style behavior via methods instead.
- Overusing inheritance merely to share utility helpers when importing plain module functions or injecting a small helper object via composition keeps both classes simpler and easier to test in isolation. Remember also to keep constructors focused on assigning validated state rather than launching async I/O or registering global listeners inside `constructor()`. Use static factory methods (`static async connect(...)`) whenever initialization requires asynchronous setup.

#### Example: extends/super polymorphism and composition-based service

```js
class Shape {
  #name;
  constructor(name) { this.#name = name; }
  get name() { return this.#name; }
  area() { throw new Error("Subclass must implement area()"); }
  describe() { return `${this.#name} (area=${this.area().toFixed(2)})`; }
}

class Rectangle extends Shape {
  #w; #h;
  constructor(w, h) {
    super("Rectangle");
    this.#w = w;
    this.#h = h;
  }
  area() { return this.#w * this.#h; }
}

class Circle extends Shape {
  #r;
  constructor(r) {
    super("Circle");
    this.#r = r;
  }
  area() { return Math.PI * this.#r * this.#r; }
}

const shapes = [new Rectangle(3, 4), new Circle(2)];
for (const s of shapes) console.log(s.describe());

// Composition: AlertService accepts any { send(msg) } notifier
class AlertService {
  #notifiers;
  constructor(notifiers) { this.#notifiers = notifiers; }
  broadcast(msg) { for (const n of this.#notifiers) n.send(msg); }
}
const alerts = new AlertService([
  { send: (m) => console.log("[EMAIL]", m) },
  { send: (m) => console.log("[SLACK]", m) },
]);
alerts.broadcast("Build green");
```

Expected output:

```text
Rectangle (area=12.00)
Circle (area=12.57)
[EMAIL] Build green
[SLACK] Build green
```

- `Shape.describe()` calls `this.area()` polymorphically on `Rectangle` and `Circle`.
- `AlertService` uses composition with plain `{ send }` objects — zero rigid inheritance required.
