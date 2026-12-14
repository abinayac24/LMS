const defaults = { theme: "light", fontSize: 14, plugins: ["spell"] };
const prefs = { fontSize: 16 };
const settings = { ...defaults, ...prefs };
console.log(settings);

settings.plugins.push("grammar");
console.log(defaults.plugins);

const user = { name: "Ana", address: { city: "Paris", zip: "75001" } };
const moved = { ...user, address: { ...user.address, city: "Lyon" } };
console.log(user.address.city, moved.address.city, user.address === moved.address);

const deep = structuredClone(defaults);
deep.plugins.push("lint");
console.log(defaults.plugins.length, deep.plugins.length);

const target = { a: 1 };
const result = Object.assign(target, { b: 2 }, { a: 3 });
console.log(target, result === target);
