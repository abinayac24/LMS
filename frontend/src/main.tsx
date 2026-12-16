import "@/styles/globals.css";
import { QueryClientProvider } from "@tanstack/react-query";
import * as React from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider, type createBrowserRouter } from "react-router-dom";
import { Toaster } from "sonner";
import { queryClient } from "@/lib/queryClient";
import { useAuth } from "@/stores/authStore";
import { applyTheme, useTheme } from "@/stores/themeStore";

applyTheme(useTheme.getState().theme);

function App({ router }: { router: ReturnType<typeof createBrowserRouter> }) {
  const bootstrap = useAuth((s) => s.bootstrap);
  React.useEffect(() => {
    void bootstrap();
  }, [bootstrap]);
  const theme = useTheme((s) => s.theme);
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      <Toaster position="top-right" richColors closeButton theme={theme} />
    </QueryClientProvider>
  );
}

// Each portal is its own build: VITE_PORTAL=student (Student Portal, port 5174) contains only its own
// routes; the default build is the institution admin/staff app (port 5173). The Super Admin console
// (port 5172) is a separate app in ../platform-console.
async function start() {
  const portal = import.meta.env.VITE_PORTAL;
  const { router } = await (portal === "student"
    ? import("@/router.student")
    : import("@/router"));
  createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <App router={router} />
    </React.StrictMode>,
  );
}

void start();
