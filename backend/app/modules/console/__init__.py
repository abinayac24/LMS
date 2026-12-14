"""Server-to-server link used by the Super Admin console (port 5172).

The console keeps its own accounts, roles and audit trail in the `platform` schema, which this
application cannot read. What it needs from the LMS (create / read / suspend an organization, set its
campus limit, issue the first administrator's invitation) arrives here, authenticated by a shared
secret, and runs through the same provisioning code paths as everything else. Nothing here is
reachable from a browser session: no JWT, no cookie.
"""
