let visitors = 0;
visitors = visitors + 1;
visitors += 2;
console.log("visitors:", visitors);

const siteName = "Book Corner";
console.log("site:", siteName);

const shelf = ["novel"];
shelf.push("atlas");
console.log("shelf:", shelf);

let notSetYet;
console.log("notSetYet:", notSetYet);

try {
  siteName = "Other";
} catch (err) {
  console.log(err.name + ": " + err.message);
}
