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
