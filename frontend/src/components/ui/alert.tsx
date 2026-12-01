import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";

import { cn } from "@/lib/utils";

const alertVariants = cva("rounded-md border px-3 py-2 text-sm", {
  variants: {
    variant: {
      danger: "border-danger/30 bg-danger/10 text-danger",
      success: "border-success/30 bg-success/10 text-success",
      info: "border-info/30 bg-info/10 text-info",
    },
  },
  defaultVariants: { variant: "info" },
});

export interface AlertProps
  extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof alertVariants> {}

// Callers set the ARIA role: "alert" for errors that must be announced, "status" otherwise.
export function Alert({ className, variant, ...props }: AlertProps) {
  return <div className={cn(alertVariants({ variant }), className)} {...props} />;
}
