"""Offline Moodle backup (.mbz) -> AgnoHire course package converter (Phase 1, standard library only).

Independent ingestion adapter: it never imports backend code, never touches a database, never uses
the network and never publishes anything. Its output is a package directory, a deterministic ZIP with
a SHA-256 sidecar, and a conversion report that a person must review before the package is promoted
into ``datasets/`` (see ``README.md``).
"""

NAME = "agnohire-moodle-converter"
VERSION = "0.1.0"
