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
