## Learning objectives

- Check that you understand the architecture, rules and security decisions in the capstone.
- Justify each decision, not only name it.

## Questions

**Q1.** *(Multiple choice (one answer))* Where should the rule 'a requester may only see their own tickets' be enforced?

- A. Only in the template
- B. Only in the controller
- C. In the service that reads the data
- D. Only in JavaScript

**Q2.** *(True or false)* A foreign key or CHECK constraint is unnecessary when the application code validates the same rule.

- True
- False

**Q3.** *(Multiple choice (one answer))* Why are the status update and the history row written in one transaction?

- A. So both succeed or both fail
- B. To make the query faster
- C. Because SQLite requires it
- D. To avoid prepared statements

**Q4.** *(Fill in the blank)* A requester asks for a ticket that belongs to someone else. The API should answer with status ___ so the ticket's existence is not revealed.

**Q5.** *(Short answer)* Why call `password_verify` against a dummy hash when the email is unknown?

**Q6.** *(Multiple choice (several answers))* Which of these belong in the HTTP layer?

- A. Mapping exceptions to status codes
- B. SQL queries
- C. CSRF token check
- D. Status workflow rules

**Q7.** *(True or false)* Editing an already applied migration is the right way to change a column in production.

- True
- False

**Q8.** *(Find the bug)* A search endpoint builds `LIKE '%$q%'` by string concatenation. What is the problem and the fix?

---

## Answer key

Try every question before reading this part.

**Q1.** C (In the service that reads the data)  
In the service layer, so every entry point (HTTP, CLI, workers) obeys it; the controller may add checks but cannot be the only place.

**Q2.** False  
Database constraints protect the data even when application code has a bug or another program writes to the database.

**Q3.** A (So both succeed or both fail)  
Both succeed or both fail, so the audit trail never disagrees with the data.

**Q4.** 404  
403 would confirm that the ticket exists.

**Q5.** So the response time is similar for unknown and known emails and does not reveal which accounts exist.  
Timing differences can be used to enumerate users.

**Q6.** A (Mapping exceptions to status codes), C (CSRF token check)  
Reading the request and converting exceptions to status codes; SQL belongs to repositories and business rules to services.

**Q7.** False  
Add a new migration; applied migrations are history that other environments rely on.

**Q8.** SQL injection; bind the value with a prepared statement and escape LIKE wildcards.  
Use `LIKE :term ESCAPE '\'` and bind `%escaped%` as a parameter.
