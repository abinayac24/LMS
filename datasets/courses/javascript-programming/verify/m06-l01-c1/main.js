const book = {
  title: "Dune",
  author: "Frank Herbert",
  year: 1965,
  tags: ["sci-fi", "classic"],
  "page count": 412,
};
console.log(book.title, book["page count"], book.publisher);
book.rating = 4.5;
book.year = 1966;
delete book.tags;
console.log(book);

const field = "author";
console.log(book[field], book.field);

const name = "Ana";
const age = 30;
const key = "email";
const person = { name, age, [key]: "ana@example.com" };
console.log(person);
console.log("age" in person, Object.hasOwn(person, "toString"), "toString" in person);
