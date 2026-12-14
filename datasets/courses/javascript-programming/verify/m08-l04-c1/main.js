const defaults = { retries: 3, timeout: 5000, cache: true };
const userOpts = { timeout: 0, cache: false };
const merged = { ...defaults, ...userOpts };
const { retries, timeout, cache } = merged;
console.log("Ex1:", retries, timeout, cache);

const staff = [
  { dept: "Eng", name: "Asha" },
  { dept: "Ops", name: "Ben" },
  { dept: "Eng", name: "Cara" },
];
const byDept = new Map();
for (const { dept, name } of staff) {
  if (!byDept.has(dept)) byDept.set(dept, []);
  byDept.get(dept).push(name);
}
console.log("Ex2:", [...byDept.entries()]);

const postA = new Set(["JS", "Node", "js"].map((s) => s.toLowerCase()));
const postB = new Set(["node", "web"].map((s) => s.toLowerCase()));
console.log("Ex3 overlap:", [...postA.intersection(postB)]);

const base = { host: "localhost", auth: { token: "dev" } };
const copy = structuredClone(base);
copy.auth.token = "prod";
console.log("Ex4 base token:", base.auth.token);

function resolveFlags(tenant, plan, names) {
  const out = new Map();
  for (const name of names) {
    out.set(name, tenant?.flags?.[name] ?? plan?.flags?.[name] ?? false);
  }
  return out;
}
const flags = resolveFlags({ flags: { darkMode: false } }, { flags: { darkMode: true, beta: true } }, ["darkMode", "beta", "sso"]);
console.log("Ex5:", [...flags.entries()]);
