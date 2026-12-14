const area = (w, h) => w * h;
function label(shape, w, h) {
  return `${shape}: ${area(w, h)}`;
}
const text = label("rect", 3, 4);
console.log(text.toUpperCase());
