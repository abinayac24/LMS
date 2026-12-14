## Learning objectives

By the end of this lesson you will be able to:

- write regular expressions with character classes, quantifiers and anchors,
- test, search, extract and replace text with regex methods,
- use flags (`g`, `i`, `m`, `u`) and capturing groups, including named groups,
- validate simple input formats and know the limits of regex.

## What a regular expression is

A **regular expression** (regex) is a pattern that describes text. In JavaScript you write it between slashes,
`/pattern/flags`, or build it from a string with `new RegExp("pattern", "flags")`.

## Building blocks

| Pattern | Matches |
|---|---|
| `abc` | the literal text "abc" |
| `.` | any character except a line break |
| `[aeiou]` | one character from the set |
| `[^0-9]` | one character NOT in the set |
| `\d`, `\w`, `\s` | digit, word character (letter, digit, _), whitespace |
| `\D`, `\W`, `\S` | the opposites |
| `^`, `$` | start and end of the string (or line with `m`) |
| `\b` | word boundary |
| `a|b` | a or b |
| `(...)` | group (captures) |
| `(?<name>...)` | named group |
| `(?:...)` | group without capturing |

Quantifiers apply to the item before them:

| Quantifier | Meaning |
|---|---|
| `*` | 0 or more |
| `+` | 1 or more |
| `?` | 0 or 1 (optional) |
| `{3}`, `{2,4}`, `{2,}` | exactly 3, 2 to 4, at least 2 |
| `*?`, `+?` | lazy versions (as few as possible) |

Special characters (`. * + ? ( ) [ ] { } ^ $ | \ /`) must be escaped with `\` to match literally: `\.` matches a dot.

## Flags

- `g` global: find all matches, not just the first.
- `i` ignore case.
- `m` multi-line: `^` and `$` match at each line.
- `u` Unicode-aware; `s` lets `.` match line breaks too.

## Methods

| Call | Result |
|---|---|
| `regex.test(str)` | `true`/`false` |
| `str.match(regex)` | without `g`: match array with groups, or `null`; with `g`: array of all matched strings |
| `str.matchAll(regexWithG)` | iterator of full match objects (with groups) |
| `str.replace(regex, replacement)` | new string; `$1`, `$<name>` refer to groups; replacement may be a function |
| `str.split(regex)` | split on a pattern |

A regex with the `g` flag remembers `lastIndex` between `test` calls; reusing one global regex for `test` on
different strings gives alternating results. Use `test` with non-global regexes.

## Validation

Anchor validation patterns with `^...$`, otherwise a valid part inside invalid text matches. Keep patterns simple:
a perfect e-mail regex does not exist; a reasonable check plus a confirmation e-mail is the real-world approach. For
structured formats (HTML, JSON, URLs) use a parser (`JSON.parse`, `new URL(...)`) instead of a regex.

## Common mistakes

- **Forgetting anchors** in validation (`/\d{4}/` accepts "abc12345xyz").
- **Not escaping `.`**: `/1.5/` also matches "125".
- **Greedy matching**: `/<.+>/` matches from the first `<` to the last `>`; use `+?`.
- **Reusing a `g` regex with `test`.**

#### Example: Testing, matching and extracting

```js
const text = "Order #A12 shipped on 2026-03-14, order #B7 on 2026-04-02.";

console.log(/order/.test(text), /order/i.test("ORDER"), /^\d{4}$/.test("2026"), /^\d{4}$/.test("x2026"));

const first = text.match(/#([A-Z])(\d+)/);
console.log(first[0], first[1], first[2], first.index);

console.log(text.match(/\d{4}-\d{2}-\d{2}/g));

for (const m of text.matchAll(/(?<year>\d{4})-(?<month>\d{2})-(?<day>\d{2})/g)) {
  const { year, month, day } = m.groups;
  console.log(`${day}/${month}/${year}`);
}
console.log("no digits".match(/\d+/));
console.log("1.5 125".match(/1.5/g), "1.5 125".match(/1\.5/g));
```

Expected output:

```text
true true true false
#A12 A 12 6
[ '2026-03-14', '2026-04-02' ]
14/03/2026
02/04/2026
null
[ '1.5', '125' ] [ '1.5' ]
```

- `/^\d{4}$/` must match the whole string, so "x2026" fails.
- Without `g`, `match` returns the first match: `[0]` is the whole match, `[1]` and `[2]` are the groups, `index`
  its position.
- With `g`, `match` returns all matched strings without groups; `matchAll` gives full match objects, here with named
  groups.
- An unescaped `.` matches any character, so "125" also matches `/1.5/`.

#### Example: Replacing and validating

```js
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
```

Expected output:

```text
[too many spaces]
14.12.2026
14/12/2026
The Lord Of The Rings
<b>bold</b> and <i>italic</i>
[ '<b>', '</b>', '<i>', '</i>' ]
ana@example.com true
bad@ false
two@@x.io false
Ravi.K@Mail.Co true
[ 'name', 'age', 'city' ]
true false
```

- `\s+` with `g` collapses every run of whitespace into one space.
- `$1`..`$3` and `$<name>` insert captured groups in the replacement.
- A replacement function receives each match and returns its replacement.
- `.+` is greedy and swallows everything up to the last `>`; `.+?` stops at the first.
- The e-mail check is intentionally simple: something, `@`, something, a dot and at least two letters.
- A global regex keeps `lastIndex`, so the second `test` on a new string starts at position 1 and fails.
