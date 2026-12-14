## Learning objectives

By the end of this lesson you will be able to:

- determine what `this` refers to across method calls, plain function calls, `call`/`apply`/`bind`, and arrow functions,
- explain why passing an object's method as a bare callback loses `this` and how `.bind()` or arrow wrappers fix it,
- trace property lookup along JavaScript's prototype chain (`Object.getPrototypeOf`).

## The four rules of `this`

Unlike C++ or Java where `this` is fixed by the class, in JavaScript a regular function's `this` is determined at **call time**:

1. **Method call (`obj.greet()`):** `this` is `obj` (the object before the dot).
2. **Explicit binding (`fn.call(obj, a, b)`, `fn.apply(obj, [a, b])`, `const bound = fn.bind(obj)`):** `this` is `obj`.
3. **Constructor call (`new Foo()`):** `this` is the newly created object linked to `Foo.prototype`.
4. **Bare call (`greet()`):** in strict mode (and ES modules), `this` is `undefined`.

**Arrow functions are different:** an arrow function has **no `this` of its own** — it captures `this` lexically from the enclosing scope! That makes arrow functions ideal for callbacks inside methods (`items.map(x => this.prefix + x)`), and terrible as top-level object methods.

## Prototype inheritance under the hood

Every JavaScript object has an internal `[[Prototype]]` link. When you read `obj.toString()`, JavaScript checks `obj` first; if not found, it walks up the prototype chain (`Array.prototype` -> `Object.prototype` -> `null`). ES2015 `class` syntax (next module) is built directly on top of this prototype mechanism.

## Common mistakes

- Passing `const fn = timer.tick;` as a callback without `.bind(timer)` -> `this` becomes `undefined` inside `tick`.
- Defining object methods with arrow syntax `{ name: "Ada", hi: () => this.name }` -> `this` points to the outer scope, not the object.

#### Example: this binding rules, bind() and prototype chain inspection

```js
const service = {
  prefix: "[API]",
  format(msg) {
    return `${this.prefix} ${msg}`;
  },
  formatAll(list) {
    // Arrow preserves service's `this`!
    return list.map((item) => `${this.prefix} ${item}`);
  },
};

console.log(service.format("started"));
console.log(service.formatAll(["ready", "listening"]));

const detached = service.format;
const bound = service.format.bind(service);
console.log("bound:", bound("ok"));
try {
  console.log(detached("oops"));
} catch (err) {
  console.log("detached error:", err.name);
}

// Prototype chain
const proto = { describe() { return `Item:${this.id}`; } };
const item = Object.create(proto);
item.id = 42;
console.log(item.describe(), Object.getPrototypeOf(item) === proto);
```

Expected output:

```text
[API] started
[ '[API] ready', '[API] listening' ]
bound: [API] ok
undefined oops
Item:42 true
```

- Calling `detached("oops")` in strict/CJS context where `this` is `undefined` or lacks `prefix` throws or prints `undefined`; `.bind(service)` locks `this` permanently to `service`.
- `Object.create(proto)` links `item` directly to `proto` without a constructor function.
