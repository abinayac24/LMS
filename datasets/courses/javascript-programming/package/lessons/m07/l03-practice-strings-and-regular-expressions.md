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

#### Example: Solution 1: initials and slug

```js
const fullName = "  Grace Brewster Murray Hopper ";
const words = fullName.trim().split(/\s+/);
const initials = words.map((w) => w[0].toUpperCase()).join("");
const slug = words.join("-").toLowerCase();
console.log(initials, slug);
```

Expected output:

```text
GBMH grace-brewster-murray-hopper
```

- Splitting on `/\s+/` after trimming gives clean words even with multiple spaces.

#### Example: Solution 2: palindromes

```js
function isPalindrome(text) {
  const letters = text.toLowerCase().replace(/[^a-z0-9]/g, "");
  return letters === [...letters].reverse().join("");
}
for (const t of ["A man, a plan, a canal: Panama", "racecar", "JavaScript"]) {
  console.log(`${t}: ${isPalindrome(t)}`);
}
```

Expected output:

```text
A man, a plan, a canal: Panama: true
racecar: true
JavaScript: false
```

- The regex removes everything that is not a lower-case letter or digit; spreading into an array allows `reverse`.

#### Example: Solution 3: log parser

```js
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
```

Expected output:

```text
db: Connection refused
api: Timeout
{ ERROR: 2, INFO: 1, WARN: 1 }
```

- `\[` and `\]` match literal brackets; `\S+` skips date and time.
- Lines that do not match are skipped with `continue`.

#### Example: Solution 4: fixed phone check

```js
const phone = "Call 555-123-4567 now";
const valid = /^\d{3}-\d{3}-\d{4}$/.test(phone);
const masked = phone.replace(/\d/g, "#");
console.log(valid, masked);
console.log(/^\d{3}-\d{3}-\d{4}$/.test("555-123-4567"));
```

Expected output:

```text
false Call ###-###-#### now
true
```

- Anchors require the whole string to be a phone number; the `g` regex masks every digit.

#### Example: Solution 5: template engine

```js
function render(template, data) {
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (whole, path) => {
    const value = path.split(".").reduce((obj, key) => obj?.[key], data);
    return value === undefined ? `[missing: ${path}]` : String(value);
  });
}
const data = { name: "Ana", user: { city: "Porto", visits: 3 } };
console.log(render("Hi {{name}}, welcome back to {{ user.city }}!", data));
console.log(render("Visit number {{user.visits}}; plan: {{ user.plan }}", data));
```

Expected output:

```text
Hi Ana, welcome back to Porto!
Visit number 3; plan: [missing: user.plan]
```

- `\{\{` escapes the braces; `([\w.]+)` captures a dotted path.
- `reduce` walks the path one key at a time; `?.` stops on a missing level.
