import { realBffSession } from "../support/real-bff-session";
import { GET } from "../../app/api/account/email/route";
import { forwardToWeb } from "../support/browser-bff";
import { expect } from "@playwright/test";
import { afterAll, test, vi } from "vitest";
import {
  createOwnedBrowserFixture,
  chromiumPage,
} from "../support/owned-browser-fixture";

declare global {
  interface Window {
    emailReads(): boolean[][];
  }
}

const fixture = createOwnedBrowserFixture("account-email");
afterAll(() => fixture.close(), 30_000);

test("an email announcement joins the pending read and refreshes only the mounted cache", async () => {
  const started = await fixture.start();
  const { url } = started;
  const page = await chromiumPage(started);
  const pending = Promise.withResolvers<undefined>();
  try {
    let reads = 0;
    const session = await realBffSession("trusted-token", {
      identityToken: "provider-token",
    });
    vi.stubGlobal(
      "fetch",
      async (input: RequestInfo | URL, init?: RequestInit) => {
        const request = new Request(input, init);
        if (
          request.url !==
            "https://identity.example.test/api/my-account/first-email" ||
          request.headers.get("authorization") !== "Bearer provider-token"
        )
          throw new Error("Unexpected identity request");
        const read = ++reads;
        if (read === 2) await pending.promise;
        return Response.json({
          email:
            read === 2
              ? "attached@example.org"
              : `reader${String(read)}@example.org`,
        });
      },
    );
    await page.route("**/api/account/email", (route) =>
      forwardToWeb(route, () => session(GET)),
    );
    await page.goto(url);
    const next = page.getByRole("button", { name: "Следующий читатель" });
    const announce = page.getByRole("button", {
      name: "Сообщить о новом адресе",
    });
    await expect(page.getByText("reader1@example.org")).toBeVisible();
    await announce.click();
    await expect.poll(() => reads).toBe(2);
    await announce.click();
    pending.resolve(undefined);
    await expect(page.getByText("attached@example.org")).toBeVisible();
    expect(reads).toBe(2);
    await next.click();
    await expect(page.getByText("reader3@example.org")).toBeVisible();
    await announce.click();
    await expect(page.getByText("reader4@example.org")).toBeVisible();
    await next.click();
    const restore = page.getByRole("button", { name: "Вернуть панель" });
    await expect(restore).toBeVisible();
    await announce.click();
    expect(await page.evaluate(() => window.emailReads())).toEqual([
      [false],
      [false],
    ]);
    expect(reads).toBe(4);
    await restore.click();
    await expect(page.getByText("reader5@example.org")).toBeVisible();
  } finally {
    pending.resolve(undefined);
    await page.close();
  }
}, 30_000);
