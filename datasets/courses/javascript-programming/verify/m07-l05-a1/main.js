const text = `  Our team ships often! Contact support@example.com or sales@example.org for help.
Shipping updates are posted with #release and #shipping tags. Does the team test every release?
Yes: the team tests every release before shipping.  `;

const emailPattern = /[\w.+-]+@[\w-]+\.[a-z]{2,}/gi;
const trimmed = text.trim();
const prose = trimmed.replace(emailPattern, " ");
const words = prose.match(/\b[a-z]+\b/gi) ?? [];
const sentences = prose.match(/[.!?]+(?=\s|$)/g) ?? [];
console.log(`Characters: ${trimmed.length}`);
console.log(`Words: ${words.length}`);
console.log(`Sentences: ${sentences.length}`);

const freq = {};
for (const w of words.map((x) => x.toLowerCase()).filter((x) => x.length >= 4)) {
  freq[w] = (freq[w] ?? 0) + 1;
}
const top = Object.entries(freq)
  .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
  .slice(0, 5);
console.log("Top words:", top.map(([w, n]) => `${w}(${n})`).join(" "));

console.log("E-mails:", trimmed.match(emailPattern));
console.log("Hashtags:", trimmed.match(/#\w+/g));

const longest = words.reduce((best, w) => (w.length > best.length ? w : best), "");
console.log("Longest word:", longest);
console.log(trimmed.replace(emailPattern, "[email hidden]").split("\n")[0]);
