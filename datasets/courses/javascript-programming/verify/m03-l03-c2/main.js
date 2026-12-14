const stock = { pens: 12, pads: 0, clips: 40 };
for (const item in stock) {
  console.log(item, stock[item]);
}
const arr = [10, 20];
for (const k in arr) {
  console.log(k, typeof k);
}
