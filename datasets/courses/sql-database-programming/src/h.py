"""Helpers and verified PostgreSQL 16 documentation links for SQL-101 modules."""

PG = "https://www.postgresql.org/docs/16/"

LK = {
    "constraints": (PG + "ddl-constraints.html", "Constraints (PostgreSQL 16 documentation)"),
    "dml": (PG + "dml.html", "Data Manipulation (PostgreSQL 16 documentation)"),
    "insert": (PG + "sql-insert.html", "INSERT reference (PostgreSQL 16 documentation)"),
    "update": (PG + "sql-update.html", "UPDATE reference (PostgreSQL 16 documentation)"),
    "delete": (PG + "sql-delete.html", "DELETE reference (PostgreSQL 16 documentation)"),
    "select": (PG + "queries.html", "Queries (PostgreSQL 16 documentation)"),
    "where": (PG + "queries-table-expressions.html", "Table Expressions and WHERE (PostgreSQL 16 documentation)"),
    "agg": (PG + "functions-aggregate.html", "Aggregate Functions (PostgreSQL 16 documentation)"),
    "groupby": (PG + "queries-table-expressions.html#QUERIES-GROUP", "GROUP BY and HAVING (PostgreSQL 16 documentation)"),
    "joins": (PG + "tutorial-join.html", "Joins tutorial (PostgreSQL 16 documentation)"),
    "union": (PG + "queries-union.html", "Combining Queries: UNION, INTERSECT, EXCEPT (PostgreSQL 16 documentation)"),
    "subqueries": (PG + "functions-subquery.html", "Subquery Expressions (PostgreSQL 16 documentation)"),
    "views": (PG + "tutorial-views.html", "Views tutorial (PostgreSQL 16 documentation)"),
    "matviews": (PG + "rules-materializedviews.html", "Materialized Views (PostgreSQL 16 documentation)"),
    "cte": (PG + "queries-with.html", "WITH Queries / Common Table Expressions (PostgreSQL 16 documentation)"),
    "window": (PG + "tutorial-window.html", "Window Functions tutorial (PostgreSQL 16 documentation)"),
    "plpgsql": (PG + "plpgsql.html", "PL/pgSQL Procedural Language (PostgreSQL 16 documentation)"),
    "procedures": (PG + "sql-createprocedure.html", "CREATE PROCEDURE (PostgreSQL 16 documentation)"),
    "triggers": (PG + "triggers.html", "Triggers (PostgreSQL 16 documentation)"),
    "tx": (PG + "tutorial-transactions.html", "Transactions tutorial (PostgreSQL 16 documentation)"),
    "mvcc": (PG + "mvcc.html", "Concurrency Control (PostgreSQL 16 documentation)"),
    "indexes": (PG + "indexes.html", "Indexes (PostgreSQL 16 documentation)"),
    "explain": (PG + "using-explain.html", "Using EXPLAIN (PostgreSQL 16 documentation)"),
    "roles": (PG + "user-manag.html", "Database Roles (PostgreSQL 16 documentation)"),
    "backup": (PG + "backup.html", "Backup and Restore (PostgreSQL 16 documentation)"),
}


def links(*keys):
    return [LK[k] for k in keys]


def C(name, source, output="@@", explain="", **kw):
    d = {"name": name, "source": source.strip("\n") + "\n", "output": output.strip("\n"), "explain": explain.strip("\n")}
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


def Q(kind, q, answer, explain, options=None, code=None):
    d = {"type": kind, "q": q.strip("\n"), "answer": answer, "explain": explain.strip("\n")}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code.strip("\n")
    return d


def S(title, description, lessons):
    return {"title": title, "description": description, "lessons": lessons}


def M(title, description, sections):
    return {"title": title, "description": description, "sections": sections}
