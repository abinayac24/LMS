import "@/styles/globals.css";
import { QueryClientProvider } from "@tanstack/react-query";
import * as React from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider, type createBrowserRouter } from "react-router-dom";
import { Toaster } from "sonner";
import { queryClient } from "@/lib/queryClient";
import { useAuth } from "@/stores/authStore";

function App({ router }: { router: ReturnType<typeof createBrowserRouter> }) {
  const bootstrap = useAuth((s) => s.bootstrap);
  React.useEffect(() => {
    void bootstrap();
  }, [bootstrap]);
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      <Toaster position="top-right" richColors closeButton />
    </QueryClientProvider>
  );
}

// The Student Portal is built with VITE_PORTAL=student: the admin and platform routes are then
// not part of the bundle at all (the condition is resolved at build time).
async function start() {
  const { router } = await (import.meta.env.VITE_PORTAL === "student" ? import("@/router.student") : import("@/router"));
  createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <App router={router} />
    </React.StrictMode>,
  );
}

void start();
