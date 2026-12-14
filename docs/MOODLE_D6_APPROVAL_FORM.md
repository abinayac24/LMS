# Decision D6: original Moodle backup retention, access and deletion (approval form)

**Status: NOT APPROVED.** Every value below marked "Proposed" is a recommendation for the owner to accept, change or reject. Nothing here is an approval, and no approval reference exists. Real Moodle backup upload stays disabled (`MOODLE_UPLOAD_MODE=disabled`) until this form is signed and the reference is entered by the operator.

Scope: the original `.mbz` file an institution uploads (the "original"), as distinct from the converted package. The converted package is governed by the platform approval and is not covered here.

## 1. What the system does today (facts, from the code and tests)

| Topic | Current behaviour |
|---|---|
| Where originals go | Tenant-scoped object storage under `tenants/<tenant>/...` (local volume `lms_files`, or the S3-compatible adapter). No public URL exists. |
| State | Every original is `quarantined_pending_d6` (a database CHECK allows nothing else). |
| Who can read an original | Nobody through the product: no route serves it. Only the conversion worker reads it, after the malware scan. |
| Deletion | Nothing deletes or expires an original. A failed upload attempt removes its own partial file. |
| Duplicate | The same SHA-256 cannot be queued twice by one institution while a row is active. |
| Audit | Upload, scan, conversion, decision, import and retries are recorded with actor, time and package SHA-256. Platform decisions also go to the platform audit log. |
| Upload gate | `MOODLE_UPLOAD_MODE=enabled` needs `MOODLE_D6_APPROVAL_REFERENCE` (non-empty). Without it the server refuses every upload. |

## 2. Decisions required

For each row the owner chooses **Accept proposed**, **Change to ...**, or **Reject**.

| # | Decision | Proposed | Owner decision |
|---|---|---|---|
| 1 | Retention of an original | Until the platform decision (approve / reject), then at most **90 days** after the final decision or import; shorter if the institution requests deletion | |
| 2 | Authorized readers | **None** through the product. Break-glass access only by two named platform administrators, together, for an incident or dispute | |
| 3 | Approval to read an original | Written approval from the data owner **and** a second platform administrator; logged with reason | |
| 4 | Deletion and expiry | A platform-run job deletes the object when retention ends, records who/when/which SHA-256, and respects a legal hold. (Requires a database change to add original states: **not built until this is approved**) | |
| 5 | Right to early deletion | The institution may request it; the platform deletes within **7 days** unless on legal hold | |
| 6 | Storage encryption | Private bucket, server-side encryption (SSE-S3 or KMS), TLS in transit, no public access, no pre-signed URL sharing | |
| 7 | Storage backups | Originals are not copied into database dumps; object versioning off or short for the quarantine prefix so deleted originals do not linger | |
| 8 | Audit | Upload, scan result, decision, import, any read, any deletion: actor, time, reason, SHA-256; retained **at least 1 year** | |
| 9 | Privacy | Only user-data-free backups are accepted (no user data, no grades, no private messages); the reviewer confirms this before approval | |
| 10 | Rights holder | The uploader supplies rights holder and licence or grant reference; the reviewer confirms; no approval without them | |
| 11 | Incident handling | Revoke the approval, quarantine imported copies (existing platform action), notify the institution, preserve evidence, record the outcome | |
| 12 | Who may switch uploads on | Only the platform operator, and only after this form is signed | |

## 3. Legal and rights-holder requirements (owner to confirm)

- [ ] A written statement from the rights holder naming the backup, licence or grant and scope (internal use only / redistribution).
- [ ] A privacy review confirms the backup is free of personal data, or states what was removed.
- [ ] The institution that will upload the backup is named.
- [ ] Applicable data-protection obligations for stored originals are identified by the owner (not assessed here).

## 4. Approval record (to be completed by the owner; leave blank until approved)

| Field | Value |
|---|---|
| Approver name and role | |
| Date | |
| Decisions accepted (numbers) | |
| Changes to proposed values | |
| **Approval reference (e.g. ticket or document id)** | |
| Signature | |

## 5. What happens after approval (operator steps)

1. Record the reference above in the change record.
2. Build the deletion/expiry job and the original-state migration to the approved policy, with tests (not started).
3. Set `MOODLE_UPLOAD_MODE=enabled` and `MOODLE_D6_APPROVAL_REFERENCE=<reference>` in the host environment (not in git) and recreate backend and worker.
4. Verify the Dataset Setup screen shows uploads open, then follow `docs/LMS_AH_FINAL_PRODUCTION_READINESS.md` Appendix C for the first real backup.
