const fullName = "  Grace Brewster Murray Hopper ";
const words = fullName.trim().split(/\s+/);
const initials = words.map((w) => w[0].toUpperCase()).join("");
const slug = words.join("-").toLowerCase();
console.log(initials, slug);
