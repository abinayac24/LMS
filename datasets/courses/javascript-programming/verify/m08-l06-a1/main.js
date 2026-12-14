const products = [
  { sku: "P1", name: "Mouse", price: 25, tags: ["USB", "desk", "usb"], supplier: { region: "APAC" } },
  { sku: "P2", name: "Keyboard", price: 75, tags: ["usb", "mechanical"], supplier: { region: "EU" } },
  { sku: "P3", name: "Dock", price: 140, tags: ["USB", "video", "desk"] },
  { sku: "P4", name: "Stand", price: 40, tags: ["desk", "ergonomic"], supplier: { region: "APAC" } },
];

const bySku = new Map(products.map((p) => [p.sku, p]));
const tagIndex = new Map();

for (const { sku, tags } of products) {
  for (const raw of tags) {
    const tag = raw.toLowerCase();
    if (!tagIndex.has(tag)) tagIndex.set(tag, new Set());
    tagIndex.get(tag).add(sku);
  }
}

function findByAllTags(index, required) {
  if (required.length === 0) return [];
  const sets = required.map((t) => index.get(t.toLowerCase()) ?? new Set());
  let common = sets[0];
  for (let i = 1; i < sets.length; i++) {
    common = common.intersection(sets[i]);
  }
  return [...common].sort();
}

console.log("USB + desk SKUs:", findByAllTags(tagIndex, ["usb", "desk"]));

const regions = new Map();
for (const p of bySku.values()) {
  const reg = p.supplier?.region ?? "unassigned";
  regions.set(reg, (regions.get(reg) ?? 0) + 1);
}
console.log("Regions:", [...regions.entries()].sort((a, b) => a[0].localeCompare(b[0])));

const discountedP2 = { ...bySku.get("P2"), price: 65 };
console.log("P2 original/updated price:", bySku.get("P2").price, discountedP2.price);
