## Learning objectives

- model structured domain records using arrays of objects and fast ID lookup maps,
- parse external JSON defensively inside `try...catch` without crashing on malformed input,
- perform immutable updates using object/array spread syntax and export pretty-printed JSON.

## Design notes and edge cases

Build `byId` once with `Object.fromEntries` rather than repeatedly scanning the array with `.find()`. When updating book id `2` as borrowed, return a fresh array with `.map` and a shallow-copied object `{ ...b, available: false }` so the original `books` array and `byId[2]` remain unchanged.

## Assignment: Library catalogue

Build a small in-memory library catalogue that loads books from JSON text, answers queries and exports a summary as JSON.

### Requirements

1. Parse the provided JSON text of books (`id`, `title`, `author`, `year`, `genres`, `available`). Report invalid JSON without crashing.
2. Build a lookup object by `id` and print the title of book id 3.
3. Print all available books sorted by year, as `year - title (author)`.
4. Count books per genre (a book can have several genres) and print the counts sorted by genre name.
5. Mark book id 2 as borrowed without mutating the parsed data (create an updated copy) and show that the original is unchanged.
6. Export `{ total, available, genres }` as pretty-printed JSON.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Safe JSON parsing | 15 |
| Correct lookup and queries | 25 |
| Correct genre counts | 20 |
| Immutable update demonstrated | 20 |
| Correct JSON export and readability | 20 |

### Hints

- `books.map((b) => (b.id === 2 ? { ...b, available: false } : b))` produces an updated copy.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Library catalogue reference solution

```js
const text = `[
  {"id": 1, "title": "Clean Code", "author": "Robert Martin", "year": 2008, "genres": ["software"], "available": true},
  {"id": 2, "title": "Dune", "author": "Frank Herbert", "year": 1965, "genres": ["sci-fi", "classic"], "available": true},
  {"id": 3, "title": "Emma", "author": "Jane Austen", "year": 1815, "genres": ["classic", "romance"], "available": false},
  {"id": 4, "title": "Neuromancer", "author": "William Gibson", "year": 1984, "genres": ["sci-fi"], "available": true}
]`;

function parseBooks(json) {
  try {
    return JSON.parse(json);
  } catch (err) {
    console.log("Could not read catalogue:", err.message);
    return [];
  }
}

const books = parseBooks(text);
const byId = Object.fromEntries(books.map((b) => [b.id, b]));
console.log("Book 3:", byId[3].title);

console.log("Available:");
books
  .filter((b) => b.available)
  .toSorted((a, b) => a.year - b.year)
  .forEach((b) => console.log(`  ${b.year} - ${b.title} (${b.author})`));

const genres = {};
for (const genre of books.flatMap((b) => b.genres)) {
  genres[genre] = (genres[genre] ?? 0) + 1;
}
const sortedGenres = Object.fromEntries(Object.entries(genres).sort((a, b) => a[0].localeCompare(b[0])));
console.log("Genres:", sortedGenres);

const updated = books.map((b) => (b.id === 2 ? { ...b, available: false } : b));
console.log("Dune available (original/updated):", byId[2].available, updated.find((b) => b.id === 2).available);

const summary = {
  total: updated.length,
  available: updated.filter((b) => b.available).length,
  genres: sortedGenres,
};
console.log(JSON.stringify(summary, null, 2));
parseBooks("[{bad json}]");
```

Expected output:

```text
Book 3: Emma
Available:
  1965 - Dune (Frank Herbert)
  1984 - Neuromancer (William Gibson)
  2008 - Clean Code (Robert Martin)
Genres: { classic: 2, romance: 1, 'sci-fi': 2, software: 1 }
Dune available (original/updated): true false
{
  "total": 4,
  "available": 2,
  "genres": {
    "classic": 2,
    "romance": 1,
    "sci-fi": 2,
    "software": 1
  }
}
Could not read catalogue: Expected property name or '}' in JSON at position 2 (line 1 column 3)
```

- `flatMap` collects every genre of every book into one list before counting.
- The update creates a new array and a new object only for the changed book; `byId[2]` still points at the original.
- The last line shows the SyntaxError message from Node.js 22 for invalid JSON.
