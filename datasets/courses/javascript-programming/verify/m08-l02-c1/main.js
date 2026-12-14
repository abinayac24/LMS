const events = ["login", "view", "login", "purchase", "view", "login"];
const counts = new Map();
for (const ev of events) {
  counts.set(ev, (counts.get(ev) ?? 0) + 1);
}
for (const [ev, n] of counts) {
  console.log(`${ev}: ${n}`);
}

const backend = new Set(["node", "sql", "docker"]);
const fullstack = new Set(["node", "react", "docker"]);
console.log("Common:", [...backend.intersection(fullstack)]);
console.log("Backend only:", [...backend.difference(fullstack)]);
console.log("All unique:", [...backend.union(fullstack)]);
