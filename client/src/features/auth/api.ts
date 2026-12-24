/** Account requests. The server keeps the session in a cookie, so nothing here handles tokens for it. */
import { isObject, request } from "../../shared/api/http";

/** The signed-in user. */
export type Account = { id: string; email: string };

/** Check an account response. Throws if it has another shape. */
function parseAccount(value: unknown): Account {
  if (isObject(value) && typeof value.id === "string" && typeof value.email === "string") {
    return { id: value.id, email: value.email };
  }
  throw new Error("Invalid account response");
}

/** Send a POST request to an auth endpoint. */
function post(path: string, body?: object) {
  return request(`/auth/${path}`, { method: "POST", body: body && JSON.stringify(body) });
}

export const auth = {
  /** Create an account in the browser's time zone. This does not sign in. */
  register: (email: string, password: string) =>
    post("register", { email, password, time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone }),
  /** Read the signed-in account. Refused with a 401 when nobody is signed in. */
  me: async () => parseAccount(await request("/auth/me")),
  /** Verify a new account with the code from its email. */
  verify: (email: string, password: string, code: string) => post("verify-email", { email, password, code }),
  /** Email a new verification code. Refused with a 429 if asked too often. */
  resendCode: (email: string, password: string) => post("resend-code", { email, password }),
  /** Start a session and return its account. */
  login: async (email: string, password: string) => parseAccount(await post("login", { email, password })),
  /** Ask for a reset email. Succeeds whether or not the account exists. */
  forgot: (email: string) => post("forgot-password", { email }),
  /** Set a new password with the token from a reset email. */
  reset: (token: string, password: string) => post("reset-password", { token, password }),
  /** End the current session. */
  logout: () => post("logout"),
};
