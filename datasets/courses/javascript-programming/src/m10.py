from h import C, L, M, Q, S, links

L1 = L("ES2015+ Classes, Private Fields and Getters/Setters", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- define JavaScript `class`es with constructors, instance methods, and `static` helpers,
- enforce encapsulation with true ES2022 `#private` fields and `#private` methods,
- expose computed read-only or validated properties using `get` and `set` accessors.

## Modern JavaScript classes

ES2015 introduced `class` syntax as a clean, standardized blueprint over prototypes. Methods defined in a `class` body are automatically non-enumerable and run in **strict mode**, catching accidental global assignments immediately.

## True encapsulation with `#private` fields

For years JavaScript developers prefixed "private" properties with an underscore (`this._balance`), which was only a naming convention. Modern JavaScript supports **hard runtime privacy** with `#`:

- Declare `#balance = 0;` at the top of the class body.
- Trying to access `acct.#balance` outside the class throws a `SyntaxError` immediately — no external code can bypass your invariants!
- Pair `#private` fields with `get balance()` so callers can read `acct.balance` as a property while deposits/withdrawals go through validated methods.

## Real-world application and common mistakes

Domain entities (`BankAccount`, `Order`, `RateLimiter`), custom data structures, and UI widgets use classes with `#private` state and `static` factory methods (`Order.fromJSON(raw)`). Combining private fields with `get` accessors lets callers inspect read-only snapshots safely while keeping all state transitions inside validated methods. Remember that class declarations are **not hoisted** for calling before declaration (Temporal Dead Zone), omitting `new` when calling a class throws `TypeError: Class constructor ... cannot be invoked without 'new'`, and `class` methods attached as bare callbacks (`const fn = acct.deposit`) lose `this` unless wrapped in an arrow or `.bind(acct)`.
""", code=[
    C("Class with #private fields, getter, static method and invariants", r"""
class BankAccount {
  #owner;
  #balance;
  static #nextId = 100;
  #id;

  constructor(owner, initialBalance = 0) {
    if (initialBalance < 0) throw new RangeError("Initial balance cannot be negative");
    this.#id = ++BankAccount.#nextId;
    this.#owner = owner;
    this.#balance = initialBalance;
  }

  get id() { return this.#id; }
  get owner() { return this.#owner; }
  get balance() { return this.#balance; }

  deposit(amount) {
    if (amount <= 0) return false;
    this.#balance += amount;
    return true;
  }

  withdraw(amount) {
    if (amount <= 0 || amount > this.#balance) return false;
    this.#balance -= amount;
    return true;
  }

  static transfer(from, to, amount) {
    if (!from.withdraw(amount)) return false;
    to.deposit(amount);
    return true;
  }
}

const a = new BankAccount("Asha", 500);
const b = new BankAccount("Bilal", 100);
console.log("Transfer 200 ok?", BankAccount.transfer(a, b, 200));
console.log("Transfer 900 ok?", BankAccount.transfer(a, b, 900));
console.log(`#${a.id} ${a.owner}: ${a.balance}, #${b.id} ${b.owner}: ${b.balance}`);
""", r"""
Transfer 200 ok? true
Transfer 900 ok? false
#101 Asha: 300, #102 Bilal: 300
""", r"""
- `#nextId` is a private static counter shared across all instances, assigning `#101` and `#102`.
- External code can read `a.balance` via the `get balance()` accessor, but cannot mutate `#balance` directly.
"""),
], links=links("classes", "private", "oop_mosh"))

L2 = L("Inheritance (`extends`/`super`) vs Composition", 45, r"""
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
""", code=[
    C("extends/super polymorphism and composition-based service", r"""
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
""", r"""
Rectangle (area=12.00)
Circle (area=12.57)
[EMAIL] Build green
[SLACK] Build green
""", r"""
- `Shape.describe()` calls `this.area()` polymorphically on `Rectangle` and `Circle`.
- `AlertService` uses composition with plain `{ send }` objects — zero rigid inheritance required.
"""),
], links=links("classes", "proto"))

PRACTICE = L("Practice: OOP, Classes and Composition", 55, r"""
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
""", code=[
    C("Solutions 1-3 & 5: Temperature, ShoppingCart, Strategy and BoundedQueue", r"""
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
""", r"""
Ex1: 25 C = 77 F
Ex2 total cents: 1350 items: 2
Ex3 std: 11 exp: 27
Ex5: null null a b
""", r"""
- `ShoppingCart.items()` clones each item object so external mutation cannot corrupt `#items`.
- `ShippingCalculator` swaps pricing algorithms at runtime via composition.
"""),
])

QUIZ = L("Quiz: JavaScript Classes and OOP", 20, r"""
## Learning objectives

- check your understanding of ES classes, `#private` fields, `get`/`set`, `static`, `extends`, and composition.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What happens when code outside a class tries to read `obj.#secret`?", 2,
      "`#private` fields are enforced at parse/runtime by JavaScript and cause a SyntaxError outside the declaring class.",
      options=["It returns undefined", "It logs a warning", "It throws a SyntaxError", "It converts #secret to a string"]),
    Q("truefalse", "A subclass using `extends` can directly read `#private` fields declared in its parent class.", False,
      "`#private` fields are strictly private to the class body where they are declared; expose values via methods or getters if subclasses need them."),
    Q("mcq", "In a derived class constructor, when must `super(...)` be called?", 0,
      "JavaScript requires `super(...)` before any reference to `this` in a subclass constructor.",
      options=["Before accessing `this`", "After setting `this` properties", "Only if the parent has arguments", "Never; it is automatic"]),
    Q("output", "What does this print?", "`20`", "`get doubled()` behaves like a computed property rather than a method call.",
      code="class Box { #v = 10; get doubled() { return this.#v * 2; } }\nconsole.log(new Box().doubled);"),
    Q("fill", "Which keyword defines a method belonging to the class itself (`ClassName.create()`) rather than instances?", "`static`",
      "`static` methods are attached to the constructor function rather than `ClassName.prototype`."),
    Q("debug", "Why does `const u = User('Ana');` throw `TypeError` for `class User {}`?",
      "ES2015 classes must be instantiated with `new User('Ana')`; calling a class without `new` is forbidden.",
      "Use `new` (or provide a `static create(...)` factory)."),
    Q("short", "Why is composition often preferred over multi-level `extends` hierarchies?",
      "Composition lets an object combine or swap independent capabilities at runtime without locking into a single rigid parent chain.",
      "Collaborators only need to satisfy the expected methods (duck typing)."),
    Q("truefalse", "Class declarations in JavaScript execute in strict mode automatically even without `'use strict';`.", True,
      "All code inside a `class` body runs in strict mode by language specification."),
])

ASSIGN = L("Assignment: Classroom Course & Enrolment System", 55, r"""
## Learning objectives

- design cooperating ES classes (`Course`, `Student`, `EnrolmentRegistry`) with `#private` fields and invariants,
- use `get` accessors, `static` helpers, and composition cleanly,
- enforce capacity limits and prevent duplicate enrolments with clear error/status reporting.

## Design notes and edge cases

Enforce seat capacity inside `Course` (`#capacity`, `#enrolled` Set of student IDs) so callers cannot push into `#enrolled` directly. Include a `Course.fromConfig({ code, title, capacity })` static factory and a `get seatsLeft()` computed getter. Test double enrolment, capacity overflow, dropping a student (freeing the seat!), and summary formatting so every branch of `EnrolmentRegistry` is exercised cleanly. Check also that dropping an unknown student ID returns `{ ok: false, reason: "not enrolled" }` rather than throwing.
""", assignment={
    "title": "Classroom course and enrolment system",
    "brief": "Build `Student`, `Course`, and `EnrolmentRegistry` classes with `#private` fields, seat-capacity invariants, drop/enrol transitions, and a roster report.",
    "requirements": [
        "`Student` stores `#id`, `#name`, `#email` with getters and `static isValidEmail(email)` validation.",
        "`Course` stores `#code`, `#title`, `#capacity`, and `#enrolled` (`Set`), exposing `get seatsLeft()` and `isFull()`.",
        "`EnrolmentRegistry` coordinates `enrol(student, course)` and `drop(studentId, course)` returning `{ ok, reason }` results.",
        "Prevent duplicate enrolment of the same student in a course and reject enrolment when `seatsLeft === 0`.",
        "Print course roster sorted by student ID and show seat availability before and after dropping a student.",
    ],
    "rubric": [("Encapsulation with #private fields", 25), ("Getters and static validation", 20),
               ("Capacity and duplicate invariants", 25), ("Clean drop & re-enrol transitions", 15),
               ("Sorted roster & code clarity", 15)],
    "hints": ["Store `Student` objects in `EnrolmentRegistry`'s `Map` by ID while `Course.#enrolled` tracks student IDs."],
    "solution": C("Enrolment system reference solution", r"""
class Student {
  #id; #name; #email;
  constructor(id, name, email) {
    if (!Student.isValidEmail(email)) throw new Error(`Invalid email: ${email}`);
    this.#id = id;
    this.#name = name;
    this.#email = email;
  }
  static isValidEmail(email) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email); }
  get id() { return this.#id; }
  get name() { return this.#name; }
  get email() { return this.#email; }
}

class Course {
  #code; #title; #capacity; #enrolled = new Set();
  constructor(code, title, capacity) {
    if (capacity < 1) throw new RangeError("Capacity must be >= 1");
    this.#code = code;
    this.#title = title;
    this.#capacity = capacity;
  }
  get code() { return this.#code; }
  get title() { return this.#title; }
  get seatsLeft() { return this.#capacity - this.#enrolled.size; }
  hasStudent(id) { return this.#enrolled.has(id); }
  _addId(id) {
    if (this.#enrolled.has(id)) return { ok: false, reason: "already enrolled" };
    if (this.seatsLeft <= 0) return { ok: false, reason: "course full" };
    this.#enrolled.add(id);
    return { ok: true };
  }
  _removeId(id) {
    return this.#enrolled.delete(id) ? { ok: true } : { ok: false, reason: "not enrolled" };
  }
  rosterIds() { return [...this.#enrolled].sort(); }
}

class EnrolmentRegistry {
  #students = new Map();
  registerStudent(s) { this.#students.set(s.id, s); }
  enrol(studentId, course) {
    if (!this.#students.has(studentId)) return { ok: false, reason: "unknown student" };
    return course._addId(studentId);
  }
  drop(studentId, course) { return course._removeId(studentId); }
  printRoster(course) {
    const names = course.rosterIds().map((id) => `${id}:${this.#students.get(id).name}`);
    console.log(`${course.code} (${course.seatsLeft} seats left): ${names.join(", ") || "empty"}`);
  }
}

const reg = new EnrolmentRegistry();
const s1 = new Student("S02", "Bilal", "bilal@uni.test");
const s2 = new Student("S01", "Asha", "asha@uni.test");
const s3 = new Student("S03", "Cara", "cara@uni.test");
[s1, s2, s3].forEach((s) => reg.registerStudent(s));

const js = new Course("JS-101", "JavaScript", 2);
console.log("Enrol S02:", reg.enrol("S02", js));
console.log("Dup S02:", reg.enrol("S02", js));
console.log("Enrol S01:", reg.enrol("S01", js));
console.log("Full S03:", reg.enrol("S03", js));
reg.printRoster(js);

console.log("Drop S02:", reg.drop("S02", js));
console.log("Enrol S03:", reg.enrol("S03", js));
reg.printRoster(js);
""", r"""
Enrol S02: { ok: true }
Dup S02: { ok: false, reason: 'already enrolled' }
Enrol S01: { ok: true }
Full S03: { ok: false, reason: 'course full' }
JS-101 (0 seats left): S01:Asha, S02:Bilal
Drop S02: { ok: true }
Enrol S03: { ok: true }
JS-101 (0 seats left): S01:Asha, S03:Cara
""", r"""
- Enrolling `S02` twice is rejected; `S03` is rejected when capacity (2) is full, then succeeds once `S02` drops.
- `rosterIds()` sorts IDs so `S01` appears before `S03`.
"""),
})

MODULE = M("Object-Oriented JavaScript: Classes and Composition", "ES2015+ classes, #private fields, getters and setters, static methods, extends/super and composition.", [
    S("Concepts", "Classes, encapsulation and composition.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
