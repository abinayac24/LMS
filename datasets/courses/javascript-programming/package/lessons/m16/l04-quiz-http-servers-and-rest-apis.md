## Learning objectives

- check your understanding of `node:http`, `URL` query parsing, HTTP methods, status codes, and body streaming.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which HTTP status code should a `POST` endpoint return when it successfully creates a new resource?

- A. 200 OK
- B. 201 Created
- C. 204 No Content
- D. 400 Bad Request

**Q2.** *(True or false)* Returning `200 OK` with `{ "error": "User not found" }` is recommended REST API practice.

- True
- False

**Q3.** *(Fill in the blank)* Which built-in JavaScript class cleanly splits `req.url` into `.pathname` and `.searchParams`?

**Q4.** *(Multiple choice (one answer))* What causes `Error [ERR_HTTP_HEADERS_SENT]: Cannot set headers after they are sent to the client`?

- A. Sending JSON larger than 1 KB
- B. Using async/await in createServer
- C. Forgetting `return` after `res.end(...)` and writing a second response
- D. Using DELETE instead of GET

**Q5.** *(Find the bug)* Why must `readJsonBody(req)` enforce a maximum byte limit on incoming request chunks?

**Q6.** *(Multiple choice (one answer))* Which status code is standard for a successful `DELETE /items/5` with an empty response body?

- A. 201
- B. 202
- C. 204
- D. 304

**Q7.** *(Short answer)* Why is separating REST routing from domain/repository functions beneficial?

---

## Answer key

Try every question before reading this part.

**Q1.** B (201 Created)  
`201 Created` communicates that a new resource was created; `200 OK` is for general reads/updates.

**Q2.** False  
Missing resources should return `404 Not Found` so HTTP clients and monitors distinguish failures from successes.

**Q3.** `URL`  
`new URL(req.url, 'http://localhost')` parses paths and decoded query parameters reliably.

**Q4.** C (Forgetting `return` after `res.end(...)` and writing a second response)  
Calling `res.writeHead()` or `res.end()` a second time after a response has already finished (often from a missing `return`).

**Q5.** Without a cap, a client sending gigabytes of data would exhaust server memory and crash the process (DoS).  
Abort and respond with `413 Payload Too Large` when byte count exceeds the limit.

**Q6.** C (204)  
`204 No Content` indicates success with no body payload.

**Q7.** Domain logic can be unit-tested directly without spinning up sockets, and the same logic can be reused by CLI tools or different web frameworks.  
Keep HTTP handlers thin.
