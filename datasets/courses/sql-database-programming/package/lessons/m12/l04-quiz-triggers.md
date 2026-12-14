## Learning objectives

- test your understanding of `BEFORE` vs `AFTER`, `NEW`/`OLD`/`TG_OP`, `WHEN` clauses, and trigger pitfalls.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* In a `BEFORE INSERT OR UPDATE ... FOR EACH ROW` trigger, which statement applies your modifications to `NEW`?

- A. RETURN OLD;
- B. RETURN NEW;
- C. RETURN NULL;
- D. RETURN TRUE;

**Q2.** *(Multiple choice (one answer))* Which trigger timing is appropriate for writing rows into an external `audit_log` table?

- A. BEFORE INSERT
- B. INSTEAD OF
- C. AFTER INSERT OR UPDATE OR DELETE
- D. TRUNCATE

**Q3.** *(True or false)* In PostgreSQL, `OLD` is populated during an `INSERT` trigger.

- True
- False

**Q4.** *(Fill in the blank)* Which built-in PL/pgSQL trigger variable contains `'INSERT'`, `'UPDATE'`, or `'DELETE'`?

**Q5.** *(Find the bug)* Why does running `UPDATE my_table SET updated_at = now() WHERE id = NEW.id;` inside an `AFTER UPDATE` trigger on `my_table` fail?

**Q6.** *(True or false)* Adding `WHEN (OLD.status IS DISTINCT FROM NEW.status)` on `CREATE TRIGGER` skips calling the trigger function when `status` did not change.

- True
- False

**Q7.** *(Short answer)* When should you use a `CHECK` constraint or `CREATE PROCEDURE` instead of a trigger?

---

## Answer key

Try every question before reading this part.

**Q1.** B (RETURN NEW;)  
`RETURN NEW;` forwards the modified `NEW` record; `RETURN NULL;` silently skips the row.

**Q2.** C (AFTER INSERT OR UPDATE OR DELETE)  
`AFTER` triggers run only after constraints and `BEFORE` triggers succeed and `NEW` is finalized.

**Q3.** False  
`OLD` is `NULL` on `INSERT` and populated on `UPDATE` and `DELETE`; `NEW` is `NULL` on `DELETE`.

**Q4.** TG_OP  
`TG_OP` identifies the triggering DML operation.

**Q5.** It triggers the `AFTER UPDATE` trigger again recursively until PostgreSQL aborts with a stack-depth error. Use a `BEFORE UPDATE` trigger and assign `NEW.updated_at := now(); RETURN NEW;`.  
Never issue an `UPDATE` on the same table inside its own row-level `AFTER UPDATE` trigger without a termination guard.

**Q6.** True  
`WHEN` filters before entering the PL/pgSQL runtime, improving bulk-update performance.

**Q7.** Use `CHECK` constraints for single-row column invariants (declarative, faster, impossible to bypass) and `CREATE PROCEDURE` for explicit multi-table workflows so side effects stay transparent.  
Reserve triggers for cross-row table invariants, timestamps, and audit logs.
