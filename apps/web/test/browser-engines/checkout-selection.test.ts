import { realBffSession } from "../support/real-bff-session";
import { POST } from "../../app/api/account/billing/quote/route";
import { interceptBackendHttp } from "../support/backend-http";
import { forwardToWeb } from "../support/browser-bff";
import { expect } from "@playwright/test";
import { afterAll, test } from "vitest";
import { z } from "zod";
import {
  createOwnedBrowserFixture,
  chromiumPage,
} from "../support/owned-browser-fixture";
import { savedQuote, supportOffer } from "../fixtures/billing.fixtures";

const quoteInput = z.object({ productId: z.uuid() });
const fixture = createOwnedBrowserFixture("checkout-selection");
afterAll(() => fixture.close(), 30_000);

test("a late quote for the previous checkout selection cannot reenable payment", async () => {
  const started = await fixture.start();
  const { url } = started;
  const page = await chromiumPage(started);
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => {
    pageErrors.push(error.message);
  });
  const releaseOld = Promise.withResolvers<undefined>();
  const releaseCurrent = Promise.withResolvers<undefined>();
  try {
    let requests = 0;
    const session = await realBffSession();
    interceptBackendHttp(async (request) => {
      if (new URL(request.url).pathname !== "/accounts/current/billing/quote")
        throw new Error("Unexpected backend request");
      const observed = ++requests;
      const payload = quoteInput.parse(await request.json());
      if (payload.productId === supportOffer.product?.id) {
        await releaseOld.promise;
        return Response.json(savedQuote);
      }
      if (observed === 3) await releaseCurrent.promise;
      return Response.json({ code: "quote_changed" }, { status: 409 });
    });
    await page.route("**/api/account/billing/quote", (route) =>
      forwardToWeb(route, (request) => session(() => POST(request))),
    );
    await page.goto(url);
    await expect
      .poll(() => {
        expect(pageErrors).toEqual([]);
        return requests;
      })
      .toBe(1);
    await page.getByRole("button", { name: "Вариант B" }).click();
    const retry = page.getByRole("button", { name: "Обновить условия" });
    await expect(retry).toBeEnabled();
    await retry.click();
    await expect.poll(() => requests).toBe(3);
    const delivered = page.waitForResponse(
      (response) =>
        response.url().endsWith("/api/account/billing/quote") &&
        quoteInput.parse(response.request().postDataJSON()).productId ===
          supportOffer.product?.id,
    );
    releaseOld.resolve(undefined);
    expect(await (await delivered).finished()).toBeNull();
    releaseCurrent.resolve(undefined);
    await expect(page.getByRole("alert")).toBeVisible();
    await expect(
      page.getByRole("button", {
        name: /^(?:Оплатить |Оформить подписку и оплатить )/u,
      }),
    ).toBeDisabled();
    await expect(retry).toBeEnabled();
  } finally {
    releaseOld.resolve(undefined);
    releaseCurrent.resolve(undefined);
    await page.close();
  }
}, 30_000);
