from h import C, L, Q, S, M, links

L1 = L("Working with Strings", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- use template literals, escape sequences and multi-line strings,
- access characters and search inside strings,
- transform strings with the most important methods,
- explain string immutability and Unicode pitfalls.

## Creating strings

```js
const a = 'single';
const b = "double";
const c = `template with ${a} and
a line break`;
```

Escape sequences inside quotes: `\n` new line, `\t` tab, `\\` backslash, `\"` and `\'` quotes, `\u00e9` a Unicode
character. Template literals keep real line breaks and only need `` \` `` and `\${` escaped.

## Characters and length

- `s.length` is the number of UTF-16 code units (usually the number of characters).
- `s[0]` or `s.at(-1)` reads a character; out of range gives `undefined`.
- Strings are **immutable**: `s[0] = "X"` does nothing. Every method returns a new string.

Some characters (most emoji, some rare scripts) use two code units, so `"😀".length` is 2. `[...s]` and `for...of`
split by code points, which is safer for such text.

## Searching

| Method | Returns |
|---|---|
| `includes(sub)` | boolean |
| `startsWith(sub)`, `endsWith(sub)` | boolean |
| `indexOf(sub)`, `lastIndexOf(sub)` | position or -1 |
| `search(regex)` | position of first regex match or -1 |

All searches are case-sensitive; compare lower-cased copies for case-insensitive checks.

## Transforming

| Method | Example | Result |
|---|---|---|
| `toUpperCase()`, `toLowerCase()` | `"Hi".toUpperCase()` | `"HI"` |
| `trim()`, `trimStart()`, `trimEnd()` | `"  x ".trim()` | `"x"` |
| `slice(start, end)` | `"JavaScript".slice(0, 4)` | `"Java"` |
| `slice(-n)` | `"JavaScript".slice(-6)` | `"Script"` |
| `replace(a, b)`, `replaceAll(a, b)` | `"a-b-c".replaceAll("-", "+")` | `"a+b+c"` |
| `split(sep)` | `"a,b".split(",")` | `["a", "b"]` |
| `padStart(n, ch)`, `padEnd(n, ch)` | `"7".padStart(3, "0")` | `"007"` |
| `repeat(n)` | `"ab".repeat(3)` | `"ababab"` |

`array.join(sep)` is the reverse of `split`. `replace` with a string replaces only the first occurrence.

## Comparing strings

`===` compares exactly. `<`/`>` compare code units (upper-case before lower-case). For human ordering use
`a.localeCompare(b)`. For case-insensitive equality compare `a.toLowerCase() === b.toLowerCase()`.

## Building strings efficiently

Template literals for formatting; for many pieces, collect them in an array and `join` once. Modern engines make
`+=` in a loop fast enough for normal sizes, so choose what reads best.

## Common mistakes

- **Expecting a method to change the string in place**: `name.trim();` alone does nothing; assign the result.
- **Using `replace` to replace all occurrences**: use `replaceAll` or a regex with the `g` flag.
- **Case-sensitive comparisons of user input.**
- **Confusing `slice(start, end)` with a length**: the second argument is an end index (excluded).
""", code=[
    C("Searching and transforming strings", r"""
const title = "  JavaScript: The Good Parts  ";
const clean = title.trim();
console.log(`[${clean}]`, clean.length);
console.log(clean.toUpperCase(), clean.toLowerCase());
console.log(clean.includes("Good"), clean.includes("good"), clean.startsWith("Java"), clean.endsWith("Parts"));
console.log(clean.indexOf("a"), clean.lastIndexOf("a"), clean.indexOf("z"));
console.log(clean.slice(0, 10), "|", clean.slice(-5), "|", clean.at(-1));
console.log("a-b-c".replace("-", "+"), "a-b-c".replaceAll("-", "+"));
console.log("red,green,,blue".split(","), "abc".split(""));
console.log("7".padStart(3, "0"), "ab".repeat(3), ["x", "y"].join("/"));
title.trim();
console.log(title.length);
""", r"""
[JavaScript: The Good Parts] 26
JAVASCRIPT: THE GOOD PARTS javascript: the good parts
true false true true
1 22 -1
JavaScript | Parts | s
a+b-c a+b+c
[ 'red', 'green', '', 'blue' ] [ 'a', 'b', 'c' ]
007 ababab x/y
30
""", r"""
- `trim` returns a new string; `title` itself still has its spaces (length 30), as the last line shows.
- `includes` is case-sensitive.
- `slice(-5)` takes the last five characters.
- `replace` with a string changes only the first match; `replaceAll` changes every match.
- Splitting `",,"` yields an empty string between the commas.
"""),
    C("Escapes, multi-line text and Unicode", r"""
const path = "C:\\Users\\dev";
const quote = 'She said "hi" and it\'s fine';
console.log(path);
console.log(quote);
console.log("Tab\tseparated\nnew line");
const report = `Name:\t${"Ana"}
Score:\t${9 * 10}`;
console.log(report);
console.log("caf\u00e9");
const smile = "hi 😀";
console.log(smile.length, [...smile].length);
console.log("apple" < "Banana", "apple".localeCompare("Banana", "en"));
const a = "Hello";
const b = "hello";
console.log(a === b, a.toLowerCase() === b.toLowerCase());
""", r"""
C:\Users\dev
She said "hi" and it's fine
Tab	separated
new line
Name:	Ana
Score:	90
café
5 4
false -1
false true
""", r"""
- `\\` produces one backslash; `\'` allows an apostrophe inside single quotes.
- `\t` is a tab character and `\n` a new line.
- The emoji uses two UTF-16 code units, so `length` is 5 although `[...smile]` (code points) gives 4.
- `"a"` (97) is greater than `"B"` (66), so `<` gives false, while `localeCompare` puts "apple" first (-1).
"""),
], links=links("string"))

L2 = L("Regular Expressions", 45, r"""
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
""", code=[
    C("Testing, matching and extracting", r"""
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
""", r"""
true true true false
#A12 A 12 6
[ '2026-03-14', '2026-04-02' ]
14/03/2026
02/04/2026
null
[ '1.5', '125' ] [ '1.5' ]
""", r"""
- `/^\d{4}$/` must match the whole string, so "x2026" fails.
- Without `g`, `match` returns the first match: `[0]` is the whole match, `[1]` and `[2]` are the groups, `index`
  its position.
- With `g`, `match` returns all matched strings without groups; `matchAll` gives full match objects, here with named
  groups.
- An unescaped `.` matches any character, so "125" also matches `/1.5/`.
"""),
    C("Replacing and validating", r"""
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
""", r"""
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
""", r"""
- `\s+` with `g` collapses every run of whitespace into one space.
- `$1`..`$3` and `$<name>` insert captured groups in the replacement.
- A replacement function receives each match and returns its replacement.
- `.+` is greedy and swallows everything up to the last `>`; `.+?` stops at the first.
- The e-mail check is intentionally simple: something, `@`, something, a dot and at least two letters.
- A global regex keeps `lastIndex`, so the second `test` on a new string starts at position 1 and fails.
"""),
], links=links("regex", "string"))

PRACTICE = L("Practice: Strings and Regular Expressions", 50, r"""
## Learning objectives

- practise string manipulation and regex patterns on realistic text.

## Exercise 1 (beginner): Initials and slug

Turn `"  Grace Brewster Murray Hopper "` into initials `GBMH` and a URL slug `grace-brewster-murray-hopper`.

## Exercise 2 (intermediate): Palindromes

Write `isPalindrome(text)` ignoring case, spaces and punctuation. Test "A man, a plan, a canal: Panama", "racecar" and
"JavaScript".

## Exercise 3 (intermediate): Log parser

Lines look like `2026-12-01 10:15:02 ERROR [db] Connection refused`. Extract level and component with a named-group
regex and count lines per level.

## Exercise 4 (debugging)

```js
const phone = "Call 555-123-4567 now";
const valid = /\d{3}-\d{3}-\d{4}/.test(phone);
const masked = phone.replace("\d", "#");
console.log(valid, masked);
```

Intended: `valid` should be false for text that is not only a phone number, and every digit should be masked. Bugs: the
pattern is not anchored (`^...$`), and `replace` received a **string** `"\d"` (which is just `"d"`), not a regex. Use
`/^\d{3}-\d{3}-\d{4}$/` and `phone.replace(/\d/g, "#")`.

## Exercise 5 (advanced): Real-world scenario, a template engine

Write `render(template, data)` that replaces `{{ name }}` placeholders (spaces optional) with values from `data`,
supports dotted paths like `{{ user.city }}`, and leaves unknown placeholders as `[missing: path]`.
""", code=[
    C("Solution 1: initials and slug", r"""
const fullName = "  Grace Brewster Murray Hopper ";
const words = fullName.trim().split(/\s+/);
const initials = words.map((w) => w[0].toUpperCase()).join("");
const slug = words.join("-").toLowerCase();
console.log(initials, slug);
""", r"""
GBMH grace-brewster-murray-hopper
""", r"""
- Splitting on `/\s+/` after trimming gives clean words even with multiple spaces.
"""),
    C("Solution 2: palindromes", r"""
function isPalindrome(text) {
  const letters = text.toLowerCase().replace(/[^a-z0-9]/g, "");
  return letters === [...letters].reverse().join("");
}
for (const t of ["A man, a plan, a canal: Panama", "racecar", "JavaScript"]) {
  console.log(`${t}: ${isPalindrome(t)}`);
}
""", r"""
A man, a plan, a canal: Panama: true
racecar: true
JavaScript: false
""", r"""
- The regex removes everything that is not a lower-case letter or digit; spreading into an array allows `reverse`.
"""),
    C("Solution 3: log parser", r"""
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
""", r"""
db: Connection refused
api: Timeout
{ ERROR: 2, INFO: 1, WARN: 1 }
""", r"""
- `\[` and `\]` match literal brackets; `\S+` skips date and time.
- Lines that do not match are skipped with `continue`.
"""),
    C("Solution 4: fixed phone check", r"""
const phone = "Call 555-123-4567 now";
const valid = /^\d{3}-\d{3}-\d{4}$/.test(phone);
const masked = phone.replace(/\d/g, "#");
console.log(valid, masked);
console.log(/^\d{3}-\d{3}-\d{4}$/.test("555-123-4567"));
""", r"""
false Call ###-###-#### now
true
""", r"""
- Anchors require the whole string to be a phone number; the `g` regex masks every digit.
"""),
    C("Solution 5: template engine", r"""
function render(template, data) {
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (whole, path) => {
    const value = path.split(".").reduce((obj, key) => obj?.[key], data);
    return value === undefined ? `[missing: ${path}]` : String(value);
  });
}
const data = { name: "Ana", user: { city: "Porto", visits: 3 } };
console.log(render("Hi {{name}}, welcome back to {{ user.city }}!", data));
console.log(render("Visit number {{user.visits}}; plan: {{ user.plan }}", data));
""", r"""
Hi Ana, welcome back to Porto!
Visit number 3; plan: [missing: user.plan]
""", r"""
- `\{\{` escapes the braces; `([\w.]+)` captures a dotted path.
- `reduce` walks the path one key at a time; `?.` stops on a missing level.
"""),
])

QUIZ = L("Quiz: Strings and Regular Expressions", 20, r"""
## Learning objectives

- check your understanding of strings and regular expressions.
""", quiz=[
    Q("output", "What does this print?", "`Script`", "A negative start counts from the end.",
      code='console.log("JavaScript".slice(-6));'),
    Q("truefalse", "`s.toUpperCase()` changes the string stored in `s`.", False, "Strings are immutable; the method returns a new string."),
    Q("mcq", "Which call replaces every comma in `s`?", 3, "Both `replaceAll` and a global regex replace all occurrences; B uses a string, which replaces only the first.",
      options=["s.replace(\",\", \";\")", "s.replace(\",\")", "s.split(\",\")", "s.replaceAll(\",\", \";\")"]),
    Q("output", "What does this print?", "`[ '12', '7' ]`", "With `g`, match returns every run of digits.",
      code='console.log("a12b7".match(/\\d+/g));'),
    Q("fill", "The regex anchor that matches the end of the string is ______.", "`$`", "`^` matches the start."),
    Q("multi", "Which strings does `/^[A-Z]\\d{2}$/` match?", [0, 3],
      "One upper-case letter followed by exactly two digits and nothing else.",
      options=["A12", "a12", "AB1", "Z99", "A123"]),
    Q("debug", "This should mask every digit but prints `card 1234`. Fix it.",
      "Use a regex with the `g` flag: `s.replace(/\\d/g, \"*\")`. The string \"\\d\" is just \"d\".",
      "A string pattern is matched literally and only once.", code=r"""
const s = "card 1234";
console.log(s.replace("\d", "*"));
"""),
    Q("short", "Why should validation regexes use `^` and `$`?",
      "Without anchors the regex matches if any part of the input fits, so invalid input that merely contains a valid part is accepted.",
      "Anchors force the whole string to match."),
    Q("output", "What does this print?", "`2`", "`\"😀\"` is one code point stored as two UTF-16 code units.",
      code='console.log("😀".length);'),
    Q("mcq", "Which regex flag makes `.match()` return all matches instead of stopping at the first match?", 0,
      "The `g` (global) flag finds every match in the string rather than just the first.",
      options=["g", "i", "m", "s"]),
])

ASSIGN = L("Assignment: Text Analyser", 55, r"""
## Learning objectives

- combine string normalization (`trim`, `toLowerCase`, `replace`) with regular expressions,
- count characters, words, and sentences accurately without false positives from e-mail dots,
- rank term frequencies with multi-key sorting (`count` descending, then alphabetical tie-break).

## Design notes and edge cases

Notice why e-mail addresses are stripped into `prose` before counting words and sentences: otherwise `support@example.com` would split into three words and its dot would inflate the sentence count! Also guard `.match(...) ?? []` with nullish coalescing so inputs with zero matches return an empty array instead of `null`.
""", assignment={
    "title": "Text analyser",
    "brief": "Write a text analyser that reports statistics about a paragraph and extracts structured data from it.",
    "requirements": [
        "Use the paragraph given in the solution header (or your own of similar length).",
        "Print the number of characters (without leading/trailing spaces), words, and sentences (ending in `.`, `!` or `?`).",
        "Print the five most frequent words of 4+ letters (case-insensitive) with counts, ties alphabetical.",
        "Extract all e-mail addresses and all hashtags (`#word`) with regexes.",
        "Print the longest word and a version of the text with every e-mail address replaced by `[email hidden]`.",
    ],
    "rubric": [("Correct counts", 20), ("Correct frequency ranking", 25), ("Correct extraction with regex", 25),
               ("Correct longest word and masking", 15), ("Code clarity", 15)],
    "hints": ["`text.match(/\\b[a-z]+\\b/gi)` lists words.", "Sentences: count matches of `/[.!?]+(?=\\s|$)/g`."],
    "solution": C("Text analyser reference solution", r"""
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
""", r"""
Characters: 227
Words: 31
Sentences: 5
Top words: release(3) shipping(3) team(3) every(2) before(1)
E-mails: [ 'support@example.com', 'sales@example.org' ]
Hashtags: [ '#release', '#shipping' ]
Longest word: Shipping
Our team ships often! Contact [email hidden] or [email hidden] for help.
""", r"""
- E-mail addresses are blanked out first (`prose`), otherwise their parts would count as words and their dots as
  sentence ends.
- A sentence end is one or more of `.!?` followed by whitespace or the end of the text (a lookahead `(?=...)`
  checks without consuming), so the colon in "Yes:" does not count.
- The ranking sorts by count descending, then alphabetically, and keeps the first five. Hashtag words count too
  (`#release` contains the word "release").
- `reduce` keeps the first of several equally long words ("Shipping" appears before "shipping").
"""),
})

MODULE = M("Strings and Regular Expressions", "String methods, template literals, Unicode, and pattern matching with regular expressions.", [
    S("Concepts", "Strings and regular expressions.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
