import express from "express";
import { once } from "node:events";
import { expect, it, vi } from "vitest";
import { registerOAuthRoutes } from "../server/_core/oauth";
import { sdk } from "../server/_core/sdk";

// Before project creation the cookie suffix is still a template placeholder.
vi.mock("../shared/const.js", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../shared/const.js")>()),
  SESSION_COOKIE_SUFFIX: "202601010000000",
}));
vi.mock("../server/db", () => ({}));
vi.mock("../server/_core/sdk", () => ({
  sdk: { authenticateRequest: vi.fn(async () => ({ id: 1, openId: "fixture" })) },
}));

it("limits profile reads and session creation independently before auth, then resets", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  const app = express();
  registerOAuthRoutes(app);
  const server = app.listen(0, "127.0.0.1");
  try {
    await once(server, "listening");
    const address = server.address();
    if (!address || typeof address === "string") throw new Error("missing test port");
    const base = `http://127.0.0.1:${address.port}/api/auth`;
    const profile = () => fetch(`${base}/me`);
    const session = () => fetch(`${base}/session`, {
      method: "POST",
      headers: { Authorization: "Bearer fixture" },
    });

    for (const [request, limit] of [[profile, 120], [session, 30]] as const) {
      for (let count = 0; count < limit; count++) {
        const ok = await request();
        expect(ok.status).toBe(200);
        expect(ok.headers.has("set-cookie")).toBe(request === session);
        expect(await ok.json()).toMatchObject({ user: { id: 1 } });
      }
      vi.mocked(sdk.authenticateRequest).mockClear();
      const blocked = await request();
      expect(blocked.status).toBe(429);
      expect(blocked.headers.get("retry-after")).toBe("60");
      expect(blocked.headers.has("set-cookie")).toBe(false);
      expect(sdk.authenticateRequest).not.toHaveBeenCalled();
      await blocked.text();
    }

    vi.setSystemTime(Date.now() + 60_000);
    for (const request of [profile, session]) {
      const recovered = await request();
      expect(recovered.status).toBe(200);
      await recovered.text();
    }
  } finally {
    vi.useRealTimers();
    server.close();
  }
});
