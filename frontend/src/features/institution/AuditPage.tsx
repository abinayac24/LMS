import * as React from "react";
import { PageHeader, SearchBox } from "@/components/app/Common";
import { AuditList } from "@/components/app/AuditHistory";
import { Input, Select } from "@/components/ui/form-controls";

const ENTITIES = [
  { value: "institution", label: "Institution profile" },
  { value: "campus", label: "Campuses" },
  { value: "department", label: "Departments" },
  { value: "program", label: "Programs" },
  { value: "qualification", label: "Qualifications" },
  { value: "academic_year", label: "Academic years" },
  { value: "semester", label: "Semesters" },
  { value: "batch", label: "Batches" },
  { value: "section", label: "Sections" },
  { value: "calendar_event", label: "Calendar events" },
  { value: "tenant", label: "Email settings" },
  { value: "institution_settings", label: "Institution settings" },
];

/** Institution-wide audit history (needs the audit.read permission; the API enforces it). */
export function AuditPage() {
  const [entityType, setEntityType] = React.useState("");
  const [action, setAction] = React.useState("");
  const [from, setFrom] = React.useState("");
  const [to, setTo] = React.useState("");
  const [outcome, setOutcome] = React.useState("");
  return (
    <div className="space-y-5">
      <PageHeader title="Audit history" description="Every change made to the institution's records: who, what and when." />
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
        <Select aria-label="Record type" value={entityType} onChange={(e) => setEntityType(e.target.value)} className="w-full sm:w-52">
          <option value="">Record type: all</option>
          {ENTITIES.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </Select>
        <Select aria-label="Outcome" value={outcome} onChange={(e) => setOutcome(e.target.value)} className="w-full sm:w-44">
          <option value="">Outcome: all</option>
          <option value="denied">Refused only</option>
          <option value="success">Succeeded only</option>
        </Select>
        <SearchBox value={action} placeholder="Search action name or label…" onChange={setAction} />
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          From <Input type="date" aria-label="From date" value={from} onChange={(e) => setFrom(e.target.value)} className="w-40" />
        </label>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          To <Input type="date" aria-label="To date" value={to} onChange={(e) => setTo(e.target.value)} className="w-40" />
        </label>
      </div>
      <AuditList pageSize={20} filters={{ entityType, action, from, to, outcome }} />
    </div>
  );
}
