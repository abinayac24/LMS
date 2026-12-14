const list = ["milk", "eggs"];
list.push("bread");
list.unshift("coffee");
const i = list.indexOf("eggs");
if (i !== -1) {
  list.splice(i, 1);
}
list.forEach((item, index) => console.log(`${index + 1}. ${item}`));
