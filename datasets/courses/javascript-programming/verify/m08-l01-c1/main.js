const config = {
  host: "api.example.com",
  retries: 0,
  tls: { enabled: true },
};

const { host, port = 443, retries, tls: { enabled: tlsOn } } = config;
console.log(`host=${host} port=${port} retries=${retries} tls=${tlsOn}`);

const scores = [98, 85, 79, 74];
const [gold, silver, ...others] = scores;
console.log("Top 2:", gold, silver, "Rest:", others);

function formatUser({ name, city = "Unknown" } = {}) {
  return `${name ?? "Guest"} (${city})`;
}
console.log(formatUser({ name: "Asha", city: "Pune" }));
console.log(formatUser());

const payload = { user: { name: "Leo" } };
console.log("Zip:", payload.user?.address?.zip ?? "N/A");
console.log("Retries kept:", config.retries ?? 3);
