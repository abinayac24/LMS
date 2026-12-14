const log = `2026-12-01 10:15:02 ERROR [db] Connection refused
2026-12-01 10:15:07 INFO [api] Request served
2026-12-01 10:16:00 WARN [cache] Miss rate high
2026-12-01 10:16:30 ERROR [api] Timeout`;
const pattern = /^\S+ \S+ (?<level>[A-Z]+) \[(?<component>\w+)\] (?<message>.*)$/;
const counts = {};
for (const line of log.split("\n")) {
  const m = line.match(pattern);
  if (!m) continue;
  const { level, component, message } = m.groups;
  counts[level] = (counts[level] ?? 0) + 1;
  if (level === "ERROR") {
    console.log(`${component}: ${message}`);
  }
}
console.log(counts);
