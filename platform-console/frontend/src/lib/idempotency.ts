// An Idempotency-Key identifies ONE user intention. Create it when a form opens (or an action is
// started) and reuse it for every retry of that same submission, so a double click or a retry after
// a timeout cannot create two records. A new submission gets a new key.
export function newIdempotencyKey(): string {
  return globalThis.crypto.randomUUID();
}
