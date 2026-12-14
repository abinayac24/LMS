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

#### Example: Class with #private fields, getter, static method and invariants

```js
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
```

Expected output:

```text
Transfer 200 ok? true
Transfer 900 ok? false
#101 Asha: 300, #102 Bilal: 300
```

- `#nextId` is a private static counter shared across all instances, assigning `#101` and `#102`.
- External code can read `a.balance` via the `get balance()` accessor, but cannot mutate `#balance` directly.
