import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorMessage, parseError } from "@/lib/api";
import { getToken, setToken } from "@/lib/auth";

afterEach(() => {
  vi.restoreAllMocks();
  setToken(null);
});

describe("api client", () => {
  it("sends the bearer token and parses JSON", async () => {
    setToken("abc");
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ id: "u1", email: "a@b.c", created_at: "" }), { status: 200 }),
    );
    const me = await api.me();
    expect(me.email).toBe("a@b.c");
    const [, init] = fetchMock.mock.calls[0];
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer abc");
  });

  it("does not call protected endpoints when signed out", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch");
    await expect(api.history(1)).rejects.toMatchObject({ status: 401 });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("turns error envelopes into ApiError", async () => {
    const err = await parseError(
      new Response(JSON.stringify({ error: { code: "file_too_large", message: "Too big." } }), { status: 413 }),
    );
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("file_too_large");
    expect(errorMessage(err)).toBe("Too big.");
  });

  it("clears the token on 401", async () => {
    setToken("expired");
    await parseError(new Response("{}", { status: 401 }));
    expect(getToken()).toBeNull();
  });

  it("explains network failures", () => {
    expect(errorMessage(new TypeError("Failed to fetch"))).toMatch(/Cannot reach the server/);
  });

  it("includes the first validation detail", () => {
    const err = new ApiError(422, "validation_error", "Some fields are invalid.", [
      { field: "hook", message: "String should have at most 150 characters" },
    ]);
    expect(errorMessage(err)).toBe("Some fields are invalid. hook: String should have at most 150 characters");
  });
});
