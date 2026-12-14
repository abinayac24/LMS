const major = Number(process.versions.node.split(".")[0]);
console.log("Node.js is installed:", typeof process.versions.node === "string");
console.log("Major version at least 18:", major >= 18);
console.log("typeof document:", typeof document);
console.log("typeof require:", typeof require);
