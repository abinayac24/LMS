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
