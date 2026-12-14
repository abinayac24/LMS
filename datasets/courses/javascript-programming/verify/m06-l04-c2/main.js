const greetings = { en: "hello", fr: "bonjour", es: "hola" };
const inverted = Object.fromEntries(Object.entries(greetings).map(([lang, word]) => [word, lang]));
console.log(inverted);
