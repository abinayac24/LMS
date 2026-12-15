## Learning objectives

Verify your understanding of EF Core tracking/projections, DI service lifetimes, REST status semantics, and deterministic AAA unit tests.

## Instructions

Answer each question carefully from memory before checking the detailed Answer Key explanations below. Pay particular attention to four high-impact areas tested regularly in .NET backend interviews and production code reviews:

1. Avoiding unnecessary EF Core change-tracking allocations with `AsNoTracking()` on read queries and preventing N+1 loops with projections or eager includes.
2. Enforcing safe ASP.NET Core Dependency Injection lifetimes so a short-lived `Scoped` `DbContext` is never trapped inside a process-wide `Singleton`.
3. Returning explicit semantic HTTP status codes (`200`, `201 Created`, `400 BadRequest`, `404 NotFound`) from Minimal API endpoints.
4. Decoupling domain clocks with `TimeProvider` so unit tests stay deterministic.

## Questions

**Q1.** *(Multiple choice (one answer))* Which EF Core LINQ method reduces memory allocation on read-only queries by skipping change-tracker snapshots?

- A. Include()
- B. AsNoTracking()
- C. SaveChanges()
- D. FromSqlRaw()

**Q2.** *(True or false)* Injecting a `Scoped` EF Core `DbContext` directly into a `Singleton` service is safe and recommended in ASP.NET Core.

- True
- False

**Q3.** *(Short answer)* What causes an N+1 query problem in an ORM like EF Core, and how do you eliminate it?

**Q4.** *(Multiple choice (one answer))* In ASP.NET Core Minimal APIs, which helper returns HTTP 201 with a `Location` header pointing to the newly created resource?

- A. Results.Ok(value)
- B. Results.NoContent()
- C. Results.Created(uri, value)
- D. Results.Accepted()

**Q5.** *(Short answer)* Why does .NET 8 provide `TimeProvider` for unit-testing time-dependent code?

---

## Answer key

Try every question before reading this part.

**Q1.** B (AsNoTracking())  
`AsNoTracking()` disables entity snapshot tracking for queries that only project or read rows.

**Q2.** False  
That causes a captive dependency bug: the `DbContext` stays alive across requests (not thread-safe!) and ASP.NET Core's scope validation throws on startup.

**Q3.** Looping over parent rows and issuing one extra database query per child collection; fix it using eager `.Include(...)` or a single `.Select(...)` DTO projection.  
Always inspect generated SQL queries in development logs.

**Q4.** C (Results.Created(uri, value))  
`Results.Created(uri, value)` emits status `201 Created` along with the `Location` header and JSON body.

**Q5.** Tests can inject a fake clock returning fixed timestamps instead of relying on `DateTime.UtcNow`, preventing flaky timing failures.  
`TimeProvider` is built directly into `System` starting in .NET 8.
