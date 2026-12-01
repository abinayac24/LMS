// Render helpers: the REAL route table and providers at a chosen address, with a fresh query
// client per test (no cache shared between tests, no retries to slow a failure test down).
import { QueryClient } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StrictMode, type ReactElement } from "react";
import { createMemoryRouter, RouterProvider, type RouteObject } from "react-router";

import { createTestRouter } from "@/app/router";
import { Providers } from "@/app/providers";

export function testQueryClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 0 } } });
}

export function renderApp(path: string, options: { strict?: boolean } = {}) {
  const router = createTestRouter([path]);
  const tree = (
    <Providers client={testQueryClient()}>
      <RouterProvider router={router} />
    </Providers>
  );
  const user = userEvent.setup();
  const view = render(options.strict ? <StrictMode>{tree}</StrictMode> : tree);
  return { router, user, ...view };
}

// One element on a route of its own (for components that need a router, such as the table).
export function renderAt(path: string, element: ReactElement, extra: RouteObject[] = []) {
  const router = createMemoryRouter([{ path: "*", element }, ...extra], { initialEntries: [path] });
  const user = userEvent.setup();
  const view = render(
    <Providers client={testQueryClient()}>
      <RouterProvider router={router} />
    </Providers>,
  );
  return { router, user, ...view };
}
