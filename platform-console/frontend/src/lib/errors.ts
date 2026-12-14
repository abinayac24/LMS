import { ApiError } from "@/api/client";

// Field-level messages from a 422 VALIDATION_ERROR: { email: "Enter a valid email address" }.
export function fieldErrorsFrom(error: unknown): Record<string, string> {
  const found: Record<string, string> = {};
  if (error instanceof ApiError && error.code === "VALIDATION_ERROR") {
    for (const detail of error.details) {
      const field = typeof detail["field"] === "string" ? detail["field"] : "";
      const message = typeof detail["message"] === "string" ? detail["message"] : "";
      if (field && message && !(field in found)) {
        found[field] = message;
      }
    }
  }
  return found;
}
