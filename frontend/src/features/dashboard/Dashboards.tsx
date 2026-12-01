import { useQuery } from "@tanstack/react-query";
import { Building2, GraduationCap, Layers, MapPin, Network, Presentation, Users, UserSquare2 } from "lucide-react";
import type * as React from "react";
import { PageHeader, StatusBadge } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { SectionHead, StaffAcademicOverview, StatStrip, StudentAcademicDashboard } from "@/features/dashboard/AcademicDashboard";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

const METRICS: { key: string; label: string; to: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { key: "campuses", label: "Campuses", to: "/app/institution/campuses", icon: MapPin },
  { key: "departments", label: "Departments", to: "/app/institution/departments", icon: Network },
  { key: "programs", label: "Programs", to: "/app/institution/programs", icon: GraduationCap },
  { key: "batches", label: "Batches", to: "/app/institution/batches", icon: Layers },
  { key: "sections", label: "Sections", to: "/app/institution/sections", icon: Building2 },
  { key: "students", label: "Active students", to: "/app/people/students", icon: Users },
  { key: "faculty", label: "Active faculty", to: "/app/people/faculty", icon: UserSquare2 },
  { key: "trainers", label: "Active trainers", to: "/app/people/trainers", icon: Presentation },
];

/** Real counters from the API, already limited to what this user is allowed to see. */
export function StaffDashboard() {
  const session = useAuth((s) => s.session)!;
  const overview = useQuery({ queryKey: ["overview"], queryFn: async () => (await api.get<Record<string, any>>("/institution/overview")).data });
  const roles = session.roles.map((r) => r.name).filter((n) => n !== "Staff Member");
  const HEADLINE = ["campuses", "programs", "students", "faculty"]; // the rest live on their own pages
  const visible = METRICS.filter((m) => HEADLINE.includes(m.key) && overview.data && m.key in overview.data);

  return (
    <div className="space-y-8">
      <PageHeader
        title={`Welcome, ${session.user.fullName.split(" ")[0]}`}
        description={`${session.tenant.name}${overview.data?.currentAcademicYear ? ` · Academic year ${overview.data.currentAcademicYear}` : ""}`}
        actions={roles.map((r) => <Badge key={r} variant="primary">{r}</Badge>)}
      />
      {overview.error ? <ErrorState error={overview.error} onRetry={() => overview.refetch()} /> : overview.isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24" />)}</div>
      ) : visible.length === 0 ? (
        <EmptyState title="No data to show yet" description="Your role does not include institution data. Ask an administrator for access if you need it." />
      ) : (
        <section className="space-y-4" aria-labelledby="inst-overview">
          <SectionHead title="Institution overview" icon={Building2} description="Counts include only the campuses, departments, sections and students your role covers." />
          <StatStrip items={visible.map((m) => ({ label: m.label, value: overview.data![m.key], to: m.to, icon: m.icon }))} />
        </section>
      )}
      <StaffAcademicOverview />
    </div>
  );
}

/** Student home: enrolment line + the academic dashboard (all figures come from `/learn/dashboard`). */
export function StudentDashboard() {
  const session = useAuth((s) => s.session)!;
  const me = useQuery({ queryKey: ["me-student"], queryFn: async () => (await api.get<any>("/me/student")).data });
  const placement = me.data
    ? [me.data.programName, me.data.batchName && `${me.data.batchName}${me.data.sectionName ? ` · ${me.data.sectionName}` : ""}`].filter(Boolean).join(" · ")
    : "";
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-x-4 gap-y-1">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Welcome, {session.user.fullName.split(" ")[0]}</h1>
          <p className="text-sm text-muted-foreground">{placement || session.tenant.name}</p>
        </div>
        {me.data?.status && <StatusBadge status={me.data.status} />}
      </div>
      <StudentAcademicDashboard />
    </div>
  );
}

export function StudentProfilePage() {
  const me = useQuery({ queryKey: ["me-student"], queryFn: async () => (await api.get<any>("/me/student")).data });
  const s = me.data;
  return (
    <div className="space-y-5">
      <PageHeader title="My profile" description="Your personal and academic details as recorded by the institution." />
      {me.isLoading ? <Skeleton className="h-64 w-full" /> : me.error ? <ErrorState error={me.error} onRetry={() => me.refetch()} /> : (
        <>
          <Card>
            <CardHeader><CardTitle>{s.fullName}</CardTitle><CardDescription>{s.email} · {s.enrollmentNo}</CardDescription></CardHeader>
            <CardContent>
              <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
                {[["Program", s.programName], ["Department", s.departmentName], ["Campus", s.campusName], ["Batch", s.batchName], ["Section", s.sectionName], ["Phone", s.phone], ["Gender", s.gender], ["Date of birth", s.dateOfBirth && formatDate(s.dateOfBirth)], ["Guardian", [s.guardianName, s.guardianPhone].filter(Boolean).join(" · ")]].map(([k, v]) => (
                  <div key={String(k)}><dt className="text-xs uppercase tracking-wide text-muted-foreground">{k}</dt><dd className="mt-0.5 font-medium">{v || "—"}</dd></div>
                ))}
              </dl>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Documents</CardTitle></CardHeader>
            <CardContent>
              {s.documents.length === 0 ? <p className="text-sm text-muted-foreground">No documents recorded.</p> : (
                <ul className="divide-y divide-border text-sm">
                  {s.documents.map((d: any) => <li key={d.id} className="flex items-center justify-between py-2"><span className="font-medium">{d.title}</span><StatusBadge status={d.status} /></li>)}
                </ul>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
