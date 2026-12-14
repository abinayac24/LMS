## Learning objectives

- check your understanding of hosts, tools and your first programs.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which program runs JavaScript files from a terminal?

- A. npm
- B. node
- C. code
- D. javac

**Q2.** *(True or false)* `document` is available in a Node.js script without any extra package.

- True
- False

**Q3.** *(Predict the output)* What does this program print?

```js
const a = 3;
const b = 4;
console.log(`${a} + ${b} = ${a + b}`);
```

**Q4.** *(Multiple choice (several answers))* Which of these are JavaScript hosts?

- A. A web browser
- B. ECMAScript
- C. Node.js
- D. The V8 engine

**Q5.** *(Fill in the blank)* The standardised name of the JavaScript language is ______.

**Q6.** *(Find the bug)* Why does this line fail, and how do you fix it?

```js
Console.log("Hi");
```

**Q7.** *(Short answer)* You installed Node.js but `node --version` says "not recognized". Give the most likely cause and fix.

**Q8.** *(Multiple choice (one answer))* What does `console.log("a", 1, true)` print?

- A. a1true
- B. a,1,true
- C. a 1 true
- D. "a" 1 true

**Q9.** *(True or false)* ES2015 (often called ES6) introduced `let`, `const`, arrow functions and classes.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** B (node)  
Node.js is the host that runs `.js` files outside a browser with `node file.js`.

**Q2.** False  
The DOM is a browser API. In Node.js `typeof document` is `"undefined"`.

**Q3.** `3 + 4 = 7`  
Inside a template literal `${a + b}` evaluates the expression: 7.

**Q4.** A (A web browser), C (Node.js)  
Browsers and Node.js are host environments. V8 is an engine used inside hosts; ECMAScript is the standard.

**Q5.** ECMAScript  
ECMA-262 defines ECMAScript; JavaScript is its best-known implementation.

**Q6.** Wrong capitalisation: `Console` is not defined. Use `console.log("Hi");`.  
JavaScript is case-sensitive; the global object is `console`.

**Q7.** The terminal was opened before installation, so it has the old PATH. Close it and open a new terminal (reboot on Windows if needed).  
Environment variables such as PATH are read when a terminal starts.

**Q8.** C (a 1 true)  
Multiple arguments are printed separated by single spaces.

**Q9.** True  
These are the headline features of the 2015 edition.
