import { expect, it } from "vitest";

import { ApiError } from "@/api/client";
import {
  fetchCurrentUser,
  getAccessToken,
  hasSession,
  refreshSession,
  signIn,
  signOut,
} from "@/auth/session";
import { callsTo, everythingPersisted, failure, ME, ok, stubApi, TOKEN } from "@/test/api";

const LOGIN = "POST /api/v1/platform/auth/login";
const REFRESH = "POST /api/v1/platform/auth/refresh";
const LOGOUT = "POST /api/v1/platform/auth/logout";
const ME_ROUTE = "GET /api/v1/platform/auth/me";

it("keeps the access token in memory only, never in storage, cookies or the URL", async () => {
  stubApi({ [LOGIN]: ok(TOKEN) });
  await signIn("admin@example.test", "a long passphrase 42");
  expect(hasSession()).toBe(true);
  expect(getAccessToken()).toBe("access-token-1");
  expect(everythingPersisted()).not.toContain("access-token-1");
});

it("sends credentials as JSON with the CSRF header and no token", async () => {
  const calls = stubApi({ [LOGIN]: ok(TOKEN) });
  await signIn("admin@example.test", "a long passphrase 42");
  const [call] = callsTo(calls, LOGIN);
  expect(call?.body).toEqual({ email: "admin@example.test", password: "a long passphrase 42" });
  expect(call?.headers["x-requested-with"]).toBe("agnohire");
  expect(call?.headers["content-type"]).toBe("application/json");
  expect(call?.headers["authorization"]).toBeUndefined();
});

it("shares ONE refresh request between concurrent callers", async () => {
  // Refresh tokens are single use; a repeat would make the server end the whole session.
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const calls = stubApi({
    [REFRESH]: async () => {
      await gate;
      return ok(TOKEN);
    },
  });
  const first = refreshSession();
  const second = refreshSession();
  release();
  expect(await Promise.all([first, second])).toEqual(["ok", "ok"]);
  expect(callsTo(calls, REFRESH)).toHaveLength(1);
  // Once it has finished, a later refresh is a new request.
  await refreshSession();
  expect(callsTo(calls, REFRESH)).toHaveLength(2);
});

it("reports anonymous (and drops the session) when the refresh cookie is not valid", async () => {
  stubApi({ [LOGIN]: ok(TOKEN), [REFRESH]: failure(401, "INVALID_REFRESH_TOKEN", "Invalid") });
  await signIn("admin@example.test", "a long passphrase 42");
  expect(await refreshSession()).toBe("anonymous");
  expect(hasSession()).toBe(false);
});

it("reports an error, without signing anyone out, when the server cannot be reached", async () => {
  stubApi({
    [LOGIN]: ok(TOKEN),
    [REFRESH]: () => {
      throw new TypeError("network down");
    },
  });
  await signIn("admin@example.test", "a long passphrase 42");
  expect(await refreshSession()).toBe("error");
  expect(hasSession()).toBe(true);
});

it("loads the current user with the bearer token", async () => {
  const calls = stubApi({ [LOGIN]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  await signIn("admin@example.test", "a long passphrase 42");
  expect(await fetchCurrentUser()).toEqual(ME);
  expect(callsTo(calls, ME_ROUTE)[0]?.headers["authorization"]).toBe("Bearer access-token-1");
});

it("refreshes first when the token is about to expire", async () => {
  const calls = stubApi({
    [LOGIN]: ok({ ...TOKEN, expires_in: 5, access_token: "short-lived" }),
    [REFRESH]: ok({ ...TOKEN, access_token: "renewed" }),
    [ME_ROUTE]: ok(ME),
  });
  await signIn("admin@example.test", "a long passphrase 42");
  await fetchCurrentUser();
  expect(callsTo(calls, REFRESH)).toHaveLength(1);
  expect(callsTo(calls, ME_ROUTE)[0]?.headers["authorization"]).toBe("Bearer renewed");
});

it("retries once with a fresh token after a 401", async () => {
  let meCalls = 0;
  stubApi({
    [LOGIN]: ok(TOKEN),
    [REFRESH]: ok({ ...TOKEN, access_token: "renewed" }),
    [ME_ROUTE]: () => {
      meCalls += 1;
      return meCalls === 1 ? failure(401, "NOT_AUTHENTICATED", "no") : ok(ME);
    },
  });
  await signIn("admin@example.test", "a long passphrase 42");
  expect(await fetchCurrentUser()).toEqual(ME);
  expect(meCalls).toBe(2);
  expect(getAccessToken()).toBe("renewed");
});

it("gives up after one retry when the server keeps answering 401", async () => {
  const calls = stubApi({
    [LOGIN]: ok(TOKEN),
    [REFRESH]: ok({ ...TOKEN, access_token: "renewed" }),
    [ME_ROUTE]: failure(401, "NOT_AUTHENTICATED", "no"),
  });
  await signIn("admin@example.test", "a long passphrase 42");
  await expect(fetchCurrentUser()).rejects.toMatchObject({ status: 401 });
  expect(callsTo(calls, ME_ROUTE)).toHaveLength(2); // the first try and exactly one retry
});

it("passes other errors (such as 403) straight through without retrying", async () => {
  const calls = stubApi({
    [LOGIN]: ok(TOKEN),
    [ME_ROUTE]: failure(403, "PLATFORM_ACCESS_DENIED", "Platform access denied"),
  });
  await signIn("admin@example.test", "a long passphrase 42");
  await expect(fetchCurrentUser()).rejects.toMatchObject({
    status: 403,
    code: "PLATFORM_ACCESS_DENIED",
  });
  expect(callsTo(calls, ME_ROUTE)).toHaveLength(1);
});

it("fails with 401 when there is no session and the refresh cookie is not valid", async () => {
  stubApi({ [REFRESH]: failure(401, "INVALID_REFRESH_TOKEN", "Invalid") });
  await expect(fetchCurrentUser()).rejects.toBeInstanceOf(ApiError);
});

it("signs out locally even when the server cannot be reached", async () => {
  const calls = stubApi({
    [LOGIN]: ok(TOKEN),
    [LOGOUT]: () => {
      throw new TypeError("network down");
    },
  });
  await signIn("admin@example.test", "a long passphrase 42");
  await signOut();
  expect(hasSession()).toBe(false);
  expect(callsTo(calls, LOGOUT)[0]?.headers["x-requested-with"]).toBe("agnohire");
});
