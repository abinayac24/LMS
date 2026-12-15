## Learning objectives

- Check your understanding of HTTP semantics, status codes and API design.
- Explain the reason behind each design rule, not only the rule itself.

## Questions

**Q1.** *(Multiple choice (one answer))* Which status code should a successful `POST` that creates a resource return?

- A. 200 OK
- B. 201 Created
- C. 204 No Content
- D. 302 Found

**Q2.** *(True or false)* A `GET` request may change data on the server as long as the URL is secret.

- True
- False

**Q3.** *(Multiple choice (one answer))* A client sends valid JSON but the `price` is negative. Which status fits best?

- A. 400
- B. 404
- C. 422
- D. 500

**Q4.** *(Multiple choice (several answers))* Which methods are idempotent?

- A. PUT
- B. DELETE
- C. POST
- D. GET

**Q5.** *(Fill in the blank)* A missing or invalid bearer token should return status ___ with a `WWW-Authenticate` header.

**Q6.** *(Find the bug)* An API returns `200 OK` with `{"error":"not found"}` when a book is missing. What is wrong?

**Q7.** *(Short answer)* Why must a JSON API read the request body from `php://input`?

**Q8.** *(True or false)* Setting `Access-Control-Allow-Origin` protects the API from non-browser clients.

- True
- False

**Q9.** *(Predict the output)* What does the router answer for `POST /books/5` when only `GET /books/{id}` exists?

```php
// routes: GET /books/{id}
// request: POST /books/5
```

---

## Answer key

Try every question before reading this part.

**Q1.** B (201 Created)  
`201 Created`, normally with a `Location` header pointing to the new resource.

**Q2.** False  
GET must be safe: caches, crawlers and prefetchers may call it at any time.

**Q3.** C (422)  
The syntax is fine but the content violates the rules: `422 Unprocessable Content`.

**Q4.** A (PUT), B (DELETE), D (GET)  
`PUT`, `DELETE`, `GET` (and `HEAD`) are idempotent; `POST` creates a new resource each time.

**Q5.** 401  
401 means the client is not authenticated; 403 means authenticated but not allowed.

**Q6.** The status code says success although the request failed; it must be `404 Not Found`.  
Clients and monitoring tools rely on the status code.

**Q7.** PHP fills `$_POST` only for form-encoded bodies, not for `application/json`.  
`file_get_contents('php://input')` returns the raw body for `json_decode`.

**Q8.** False  
CORS is enforced by browsers only; the server must still authenticate and authorise every request.

**Q9.** 405  
The path matches but the method does not: `405 Method Not Allowed` with an `Allow` header.
