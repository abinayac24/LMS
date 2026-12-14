function addOne(n) {
  n = n + 1;
  return n;
}
let count = 5;
const newCount = addOne(count);
console.log(count, newCount);

function addTag(list, tag) {
  list.push(tag);
}
const tags = ["js"];
addTag(tags, "node");
console.log(tags);

function withTag(list, tag) {
  return [...list, tag];
}
const more = withTag(tags, "web");
console.log(tags, more);
