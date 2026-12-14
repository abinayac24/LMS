"""Small helpers so the module files stay readable. Plain data only (see datasets/tools/COURSE_SPEC.md)."""


def C(name, source, output=None, explain="", **kw):
    d = {"name": name, "source": source.strip("\n"), "explain": explain.strip("\n")}
    if output is not None:
        d["output"] = output.strip("\n")
    d.update(kw)
    return d


def L(title, minutes, body, code=(), after="", links=(), quiz=None, assignment=None):
    d = {"title": title, "minutes": minutes, "body": body.strip("\n"), "code": list(code), "links": list(links)}
    if after:
        d["after"] = after.strip("\n")
    if quiz:
        d["quiz"] = quiz
    if assignment:
        d["assignment"] = assignment
    return d


def Q(type_, q, answer, explain, options=None, code=None):
    d = {"type": type_, "q": q.strip("\n"), "answer": answer, "explain": explain.strip("\n")}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code.strip("\n")
    return d


def S(title, description, lessons):
    return {"title": title, "description": description, "lessons": lessons}


def M(title, description, sections):
    return {"title": title, "description": description, "sections": sections}


# ---- verified links (HTTP 200 with curl, December 2026) ----
MDN = "https://developer.mozilla.org/en-US/docs/"
NODE = "https://nodejs.org/api/"

LK = {
    "js": (MDN + "Web/JavaScript", "JavaScript documentation (MDN Web Docs)"),
    "intro": (MDN + "Web/JavaScript/Guide/Introduction", "JavaScript Guide: Introduction (MDN Web Docs)"),
    "grammar": (MDN + "Web/JavaScript/Guide/Grammar_and_types", "Grammar and types (MDN Web Docs)"),
    "datastructs": (MDN + "Web/JavaScript/Data_structures", "JavaScript data types and data structures (MDN Web Docs)"),
    "operators": (MDN + "Web/JavaScript/Guide/Expressions_and_operators", "Expressions and operators (MDN Web Docs)"),
    "let": (MDN + "Web/JavaScript/Reference/Statements/let", "let statement reference (MDN Web Docs)"),
    "const": (MDN + "Web/JavaScript/Reference/Statements/const", "const statement reference (MDN Web Docs)"),
    "control": (MDN + "Web/JavaScript/Guide/Control_flow_and_error_handling", "Control flow and error handling (MDN Web Docs)"),
    "loops": (MDN + "Web/JavaScript/Guide/Loops_and_iteration", "Loops and iteration (MDN Web Docs)"),
    "functions": (MDN + "Web/JavaScript/Guide/Functions", "Functions guide (MDN Web Docs)"),
    "arrow": (MDN + "Web/JavaScript/Reference/Functions/Arrow_functions", "Arrow function expressions (MDN Web Docs)"),
    "scope": (MDN + "Glossary/Scope", "Scope (MDN Web Docs glossary)"),
    "array": (MDN + "Web/JavaScript/Reference/Global_Objects/Array", "Array reference (MDN Web Docs)"),
    "indexed": (MDN + "Web/JavaScript/Guide/Indexed_collections", "Indexed collections (MDN Web Docs)"),
    "objects": (MDN + "Web/JavaScript/Guide/Working_with_objects", "Working with objects (MDN Web Docs)"),
    "json": (MDN + "Web/JavaScript/Reference/Global_Objects/JSON", "JSON reference (MDN Web Docs)"),
    "string": (MDN + "Web/JavaScript/Reference/Global_Objects/String", "String reference (MDN Web Docs)"),
    "regex": (MDN + "Web/JavaScript/Guide/Regular_expressions", "Regular expressions guide (MDN Web Docs)"),
    "destructuring": (MDN + "Web/JavaScript/Reference/Operators/Destructuring", "Destructuring reference (MDN Web Docs)"),
    "spread": (MDN + "Web/JavaScript/Reference/Operators/Spread_syntax", "Spread syntax (MDN Web Docs)"),
    "rest": (MDN + "Web/JavaScript/Reference/Functions/rest_parameters", "Rest parameters (MDN Web Docs)"),
    "modules": (MDN + "Web/JavaScript/Guide/Modules", "JavaScript modules guide (MDN Web Docs)"),
    "keyed": (MDN + "Web/JavaScript/Guide/Keyed_collections", "Keyed collections: Map and Set (MDN Web Docs)"),
    "closures": (MDN + "Web/JavaScript/Closures", "Closures (MDN Web Docs)"),
    "this": (MDN + "Web/JavaScript/Reference/Operators/this", "The this keyword (MDN Web Docs)"),
    "proto": (MDN + "Web/JavaScript/Inheritance_and_the_prototype_chain", "Inheritance and the prototype chain (MDN Web Docs)"),
    "classes": (MDN + "Web/JavaScript/Reference/Classes", "Classes reference (MDN Web Docs)"),
    "private": (MDN + "Web/JavaScript/Reference/Classes/Private_properties", "Private properties (MDN Web Docs)"),
    "trycatch": (MDN + "Web/JavaScript/Reference/Statements/try...catch", "try...catch reference (MDN Web Docs)"),
    "error": (MDN + "Web/JavaScript/Reference/Global_Objects/Error", "Error reference (MDN Web Docs)"),
    "eventloop": (MDN + "Web/JavaScript/Event_loop", "The event loop (MDN Web Docs)"),
    "promises": (MDN + "Web/JavaScript/Guide/Using_promises", "Using promises (MDN Web Docs)"),
    "async": (MDN + "Web/JavaScript/Reference/Statements/async_function", "async function reference (MDN Web Docs)"),
    "dom": (MDN + "Web/API/Document_Object_Model/Introduction", "Introduction to the DOM (MDN Web Docs)"),
    "listener": (MDN + "Web/API/EventTarget/addEventListener", "addEventListener reference (MDN Web Docs)"),
    "localstorage": (MDN + "Web/API/Window/localStorage", "Window.localStorage (MDN Web Docs)"),
    "fetch": (MDN + "Web/API/Fetch_API/Using_Fetch", "Using the Fetch API (MDN Web Docs)"),
    "httpmethods": (MDN + "Web/HTTP/Methods", "HTTP request methods (MDN Web Docs)"),
    "debugging": (MDN + "Learn_web_development/Core/Scripting/Debugging_JavaScript", "Debugging JavaScript (MDN Learn)"),
    "nodedl": ("https://nodejs.org/en/download", "Download Node.js (nodejs.org)"),
    "nodeintro": ("https://nodejs.org/en/learn/getting-started/introduction-to-nodejs", "Introduction to Node.js (nodejs.org)"),
    "fs": (NODE + "fs.html", "File system module (Node.js docs)"),
    "path": (NODE + "path.html", "Path module (Node.js docs)"),
    "events": (NODE + "events.html", "Events module (Node.js docs)"),
    "process": (NODE + "process.html", "Process object (Node.js docs)"),
    "cjs": (NODE + "modules.html", "CommonJS modules (Node.js docs)"),
    "esm": (NODE + "esm.html", "ECMAScript modules (Node.js docs)"),
    "http": (NODE + "http.html", "HTTP module (Node.js docs)"),
    "test": (NODE + "test.html", "Test runner node:test (Node.js docs)"),
    "assert": (NODE + "assert.html", "Assert module (Node.js docs)"),
    "nodedebug": ("https://nodejs.org/en/learn/getting-started/debugging", "Debugging Node.js (nodejs.org)"),
    "vscode": ("https://code.visualstudio.com/download", "Download Visual Studio Code (code.visualstudio.com)"),
    "vscodenode": ("https://code.visualstudio.com/docs/nodejs/nodejs-tutorial", "Node.js tutorial in VS Code (code.visualstudio.com)"),
    "console": ("https://developer.chrome.com/docs/devtools/console", "Chrome DevTools Console overview (Chrome for Developers)"),
    "devtoolsjs": ("https://developer.chrome.com/docs/devtools/javascript", "Debug JavaScript in Chrome DevTools (Chrome for Developers)"),
    "ecma": ("https://tc39.es/ecma262/", "ECMAScript Language Specification (TC39)"),
    "eslint": ("https://eslint.org/docs/latest/use/getting-started", "Getting started with ESLint (eslint.org)"),
    "prettier": ("https://prettier.io/docs/install", "Prettier installation (prettier.io)"),
}

YT = "https://www.youtube.com/watch?v="
VID = {
    "fcc_full": (YT + "PkZNo7MFNFg", "Video: Learn JavaScript - Full Course for Beginners (freeCodeCamp.org)"),
    "traversy_crash": (YT + "hdI2bqOjy3c", "Video: JavaScript Crash Course For Beginners (Traversy Media)"),
    "dom": (YT + "0ik6X4DJKCc", "Video: JavaScript DOM Crash Course - Part 1 (Traversy Media)"),
    "async_traversy": (YT + "PoRJizFvM7s", "Video: Async JS Crash Course - Callbacks, Promises, Async Await (Traversy Media)"),
    "async_fcc": (YT + "ZYb_ZU8LNxs", "Video: Asynchronous JavaScript Course (Async/Await, Promises, Callbacks) (freeCodeCamp.org)"),
    "node_mosh": (YT + "TlB_eWDSMt4", "Video: Node.js Tutorial for Beginners: Learn Node in 1 Hour (Programming with Mosh)"),
    "oop_mosh": (YT + "PFmuCDHHpwk", "Video: Object-oriented Programming in JavaScript: Made Super Simple | Mosh (Programming with Mosh)"),
    "projects_fcc": (YT + "3PHXvlpOkf4", "Video: Build 15 JavaScript Projects - Vanilla JavaScript Course (freeCodeCamp.org)"),
}


def links(*keys):
    return [VID[k] if k in VID else LK[k] for k in keys]
