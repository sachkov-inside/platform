import type { Route } from "@playwright/test";

// The Vite fixture serves the UI. Forward its requests to the actual Web handler
// in the Next test scope, mapping the fixture origin to the configured Web origin.
export async function forwardToWeb(
  route: Route,
  handle: (request: Request) => Promise<Response>,
) {
  const input = route.request();
  const url = new URL(input.url());
  const headers = new Headers(await input.allHeaders());
  const origin = "https://inside.example.test";
  if (headers.get("origin") === url.origin) headers.set("origin", origin);
  const response = await handle(
    new Request(origin + url.pathname + url.search, {
      method: input.method(),
      headers,
      body: input.postData(),
    }),
  );
  await route.fulfill({
    status: response.status,
    headers: Object.fromEntries(response.headers),
    body: Buffer.from(await response.arrayBuffer()),
  });
}
