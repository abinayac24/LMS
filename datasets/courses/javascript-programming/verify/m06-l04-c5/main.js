const defaults = { port: 8080, debug: false, database: { host: "localhost", port: 5432, pool: 5 } };

function loadFile(text) {
  try {
    return JSON.parse(text);
  } catch {
    console.log("warning: invalid settings file, using defaults");
    return {};
  }
}
function merge(base, extra) {
  return {
    ...base,
    ...extra,
    database: { ...base.database, ...(extra.database ?? {}) },
  };
}
const fileText = '{"debug": true, "database": {"host": "db.internal", "pool": 20}}';
const cliOverrides = { port: 9000 };
const config = merge(merge(defaults, loadFile(fileText)), cliOverrides);
console.log(JSON.stringify(config, null, 2));
const fallback = merge(defaults, loadFile("{not json"));
console.log(fallback.database.host);
