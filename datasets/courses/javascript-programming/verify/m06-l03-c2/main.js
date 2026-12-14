const text = '{"name":"Ana","joined":"2026-03-01T00:00:00.000Z","scores":[7,9]}';
const plain = JSON.parse(text);
console.log(typeof plain.joined, plain.scores[1]);

const revived = JSON.parse(text, (key, value) => (key === "joined" ? new Date(value) : value));
console.log(revived.joined instanceof Date, revived.joined.getUTCFullYear());

function safeParse(input) {
  try {
    return { ok: true, value: JSON.parse(input) };
  } catch (err) {
    return { ok: false, error: err.name };
  }
}
console.log(safeParse('{"a": 1}'));
console.log(safeParse("{'a': 1}"));
console.log(safeParse('[1, 2,]'));
console.log(safeParse("null"));
