"""Reusable LMS application services.

Rules every function in this package follows:

* the only context is an :class:`~app.authz.context.AuthContext` (no FastAPI request/response);
* they ``flush`` but NEVER ``commit`` or ``rollback``: the caller (a web handler today, the import
  engine tomorrow) owns the transaction;
* idempotency (``Idempotency-Key``) is HTTP-bound and stays in the web handlers;
* authorization, validation, row locks and the audit row (``lms.*``) are exactly what the endpoint
  did before the extraction.
"""
