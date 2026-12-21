import { realBffSession } from "../support/real-bff-session";
import { POST } from "../../app/api/render-errors/route";
import { interceptBackendHttp } from "../support/backend-http";
import { forwardToWeb } from "../support/browser-bff";
import { expect } from "@playwright/test";
import { afterAll, test } from "vitest";
import {
  createOwnedBrowserFixture,
  chromiumPage,
} from "../support/owned-browser-fixture";

const fixture = createOwnedBrowserFixture("render-error");
afterAll(() => fixture.close(), 30_000);

test("the committed boundary reports changes without repeating the same error", async () => {
  const started = await fixture.start();
  const { url } = started;
  const page = await chromiumPage(started);
  try {
    const reports: unknown[] = [];
    interceptBackendHttp((request) => {
      if (new URL(request.url).pathname !== "/internal/web-telemetry")
        throw new Error("Unexpected backend request");
      return Promise.resolve(new Response(null, { status: 204 }));
    });
    await page.route("**/api/render-errors", async (route) => {
      const work: Promise<unknown>[] = [];
      const closeHandlers: (() => void)[] = [];
      const session = await realBffSession(null, {
        lifecycle: {
          waitUntil: (task) => {
            work.push(task);
          },
          onClose: (close) => {
            closeHandlers.push(close);
          },
        },
      });
      await forwardToWeb(route, async (request) => {
        const response = await session(() => POST(request));
        expect(response.status).toBe(204);
        return response;
      });
      for (const close of closeHandlers) close();
      await Promise.all(work);
      reports.push(route.request().postDataJSON());
    });
    await page.goto(url);
    await expect.poll(() => reports.length).toBe(1);
    await page.getByRole("button", { name: "Render again" }).click();
    await expect(page.getByLabel("Render count")).toHaveText("1");
    await page.getByRole("button", { name: "Replace error" }).click();
    await expect.poll(() => reports.length).toBe(2);
    await page.getByRole("button", { name: "Use public boundary" }).click();
    await expect
      .poll(() => reports)
      .toEqual([
        expect.objectContaining({
          boundary: "root",
          message: "First",
          name: "Error",
        }),
        expect.objectContaining({
          boundary: "root",
          message: "Next",
          name: "Error",
        }),
        expect.objectContaining({
          boundary: "public",
          message: "Next",
          name: "Error",
        }),
      ]);
  } finally {
    await page.close();
  }
}, 30_000);
