import { useState } from "react";
import { RouterProvider } from "react-router";

import { createAppRouter } from "@/app/router";
import { Providers } from "@/app/providers";

// The whole app: providers (server state, notifications, auth) around the route table.
export default function App() {
  const [router] = useState(createAppRouter);
  return (
    <Providers>
      <RouterProvider router={router} />
    </Providers>
  );
}
