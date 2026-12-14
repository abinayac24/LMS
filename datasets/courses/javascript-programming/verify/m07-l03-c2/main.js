function isPalindrome(text) {
  const letters = text.toLowerCase().replace(/[^a-z0-9]/g, "");
  return letters === [...letters].reverse().join("");
}
for (const t of ["A man, a plan, a canal: Panama", "racecar", "JavaScript"]) {
  console.log(`${t}: ${isPalindrome(t)}`);
}
