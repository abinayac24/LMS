const users = [
  { id: 7, name: "Ana", address: { city: "Paris" }, getTitle() { return "Dr"; } },
  { id: 9, name: "Ben" },
];
for (const u of users) {
  const city = u.address?.city ?? "unknown";
  const title = u.getTitle?.() ?? "-";
  console.log(`${u.name}: ${city}, title ${title}`);
}
const byId = Object.fromEntries(users.map((u) => [u.id, u]));
console.log(Object.keys(byId), byId[9].name, byId[3]?.name);

try {
  console.log(users[1].address.city);
} catch (err) {
  console.log(err.constructor.name, "-", err.message);
}
