const messy = "  too    many   spaces  ";
console.log(`[${messy.trim().replace(/\s+/g, " ")}]`);

const date = "2026-12-14";
console.log(date.replace(/(\d{4})-(\d{2})-(\d{2})/, "$3.$2.$1"));
console.log(date.replace(/(?<y>\d{4})-(?<m>\d{2})-(?<d>\d{2})/, "$<d>/$<m>/$<y>"));

const title = "the lord of the rings";
console.log(title.replace(/\b\w/g, (ch) => ch.toUpperCase()));

const html = "<b>bold</b> and <i>italic</i>";
console.log(html.match(/<.+>/)[0]);
console.log(html.match(/<.+?>/g));

const isEmail = (s) => /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(s);
for (const e of ["ana@example.com", "bad@", "two@@x.io", "Ravi.K@Mail.Co"]) {
  console.log(e, isEmail(e));
}
const csvLine = "name; age ;city";
console.log(csvLine.split(/\s*;\s*/));

const g = /a/g;
console.log(g.test("a"), g.test("a"));
