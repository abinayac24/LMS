## Learning objectives

- combine string normalization (`trim`, `toLowerCase`, `replace`) with regular expressions,
- count characters, words, and sentences accurately without false positives from e-mail dots,
- rank term frequencies with multi-key sorting (`count` descending, then alphabetical tie-break).

## Design notes and edge cases

Notice why e-mail addresses are stripped into `prose` before counting words and sentences: otherwise `support@example.com` would split into three words and its dot would inflate the sentence count! Also guard `.match(...) ?? []` with nullish coalescing so inputs with zero matches return an empty array instead of `null`.

## Assignment: Text analyser

Write a text analyser that reports statistics about a paragraph and extracts structured data from it.

### Requirements

1. Use the paragraph given in the solution header (or your own of similar length).
2. Print the number of characters (without leading/trailing spaces), words, and sentences (ending in `.`, `!` or `?`).
3. Print the five most frequent words of 4+ letters (case-insensitive) with counts, ties alphabetical.
4. Extract all e-mail addresses and all hashtags (`#word`) with regexes.
5. Print the longest word and a version of the text with every e-mail address replaced by `[email hidden]`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct counts | 20 |
| Correct frequency ranking | 25 |
| Correct extraction with regex | 25 |
| Correct longest word and masking | 15 |
| Code clarity | 15 |

### Hints

- `text.match(/\b[a-z]+\b/gi)` lists words.
- Sentences: count matches of `/[.!?]+(?=\s|$)/g`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Text analyser reference solution

```js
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
```

Expected output:

```text
Characters: 227
Words: 31
Sentences: 5
Top words: release(3) shipping(3) team(3) every(2) before(1)
E-mails: [ 'support@example.com', 'sales@example.org' ]
Hashtags: [ '#release', '#shipping' ]
Longest word: Shipping
Our team ships often! Contact [email hidden] or [email hidden] for help.
```

- E-mail addresses are blanked out first (`prose`), otherwise their parts would count as words and their dots as
  sentence ends.
- A sentence end is one or more of `.!?` followed by whitespace or the end of the text (a lookahead `(?=...)`
  checks without consuming), so the colon in "Yes:" does not count.
- The ranking sorts by count descending, then alphabetically, and keeps the first five. Hashtag words count too
  (`#release` contains the word "release").
- `reduce` keeps the first of several equally long words ("Shipping" appears before "shipping").
