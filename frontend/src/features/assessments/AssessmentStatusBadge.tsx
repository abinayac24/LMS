import { Badge } from "@/components/ui/badge";
import { STATUS_LABEL, type AssessmentStatus } from "./types";

const VARIANT = { draft: "neutral", published: "success", closed: "warning", archived: "neutral" } as const;

export function AssessmentStatusBadge({ status }: { status: AssessmentStatus }) {
  return <Badge variant={VARIANT[status]} dot>{STATUS_LABEL[status]}</Badge>;
}
