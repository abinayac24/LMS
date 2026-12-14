const colors = ["red", "green", "blue"];
console.log(colors[0], colors[2], colors[5], colors.at(-1), colors.length);

colors.push("yellow");
colors.unshift("black");
console.log(colors);

const last = colors.pop();
const first = colors.shift();
console.log(first, last, colors);

const removed = colors.splice(1, 1, "lime", "teal");
console.log(removed, colors);

const part = colors.slice(1, 3);
console.log(part, colors.length);

const range = Array.from({ length: 5 }, (_, i) => i * 10);
console.log(range, Array(3).fill(0));
