## Learning objectives

- use `Map`, `Set`, destructuring, spread, and optional chaining in an integrated data-indexing task,
- handle missing nested metadata safely without runtime exceptions,
- produce clean deterministic reports sorted by key.

## Design notes and edge cases

Build an inverted tag index using `Map<string, Set<string>>` (mapping normalized lowercase tag -> set of product SKUs) so duplicate tags on the same product are ignored automatically. When reading nested supplier metadata (`item.supplier?.region ?? "unknown"`), ensure items with missing `supplier` fields never throw `TypeError`. Double-check that querying an unknown tag returns an empty array `[]` cleanly rather than crashing when computing intersections, and verify that updating `discountedP2.price` leaves `bySku.get("P2").price` at `75`.

## Assignment: Inventory and tag index

Process a product list into a SKU `Map`, a tag-to-SKUs `Map<string, Set<string>>` index, and a regional count report using destructuring, `?.`, and `??`.

### Requirements

1. Load the 4 sample products (some sharing tags, one missing `supplier`) into a `Map` keyed by SKU.
2. Build a tag index `Map<string, Set<string>>` normalizing tags to lowercase.
3. Support querying `findByAllTags(tagIndex, requiredTags)` returning matching SKUs in sorted order.
4. Count products per supplier region safely (`p.supplier?.region ?? 'unassigned'`).
5. Produce an updated price view for one SKU using object spread without mutating the stored product.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| SKU Map construction | 20 |
| Tag-to-Set inverted index | 25 |
| Multi-tag intersection query | 25 |
| Safe region count with ?. and ?? | 15 |
| Immutable spread update & clarity | 15 |

### Hints

- Start `findByAllTags` from the `Set` of the first required tag and filter SKUs present in every subsequent tag's `Set`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Inventory & tag index reference solution

```js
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
```

Expected output:

```text
USB + desk SKUs: [ 'P1', 'P3' ]
Regions: [ [ 'APAC', 2 ], [ 'EU', 1 ], [ 'unassigned', 1 ] ]
P2 original/updated price: 75 65
```

- Normalizing tags to lowercase prevents `"USB"` and `"usb"` from splitting into two separate index buckets.
- `common.intersection(sets[i])` finds SKUs carrying every requested tag cleanly.
