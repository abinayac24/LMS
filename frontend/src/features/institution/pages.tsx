import { useMutation } from "@tanstack/react-query";
import { Building2, CheckCircle2, Star } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { StatusBadge } from "@/components/app/Common";
import { Badge } from "@/components/ui/badge";
import { ResourcePage, useInvalidate, type ResourceConfig, type Row } from "@/features/resource/ResourcePage";
import type { DetailConfig } from "@/features/resource/DetailPage";
import { api, errorMessage } from "@/lib/api";
import { LIFECYCLE_OPTIONS, useLifecycle } from "@/features/institution/lifecycle";
import { ProgramCampusesDialog } from "@/features/institution/ProgramCampuses";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";

const code = (r: any) => `${r.name} (${r.code})`;
const dash = (v: unknown) => (v === null || v === undefined || v === "" ? <span className="text-muted-foreground">—</span> : (v as React.ReactNode));
const strong = (v: React.ReactNode) => <span className="font-medium">{v}</span>;

const DEGREES = [
  { value: "certificate", label: "Certificate" },
  { value: "diploma", label: "Diploma" },
  { value: "undergraduate", label: "Undergraduate" },
  { value: "postgraduate", label: "Postgraduate" },
  { value: "doctorate", label: "Doctorate" },
];

const CAMPUS_TYPES = [
  { value: "main", label: "Main campus" },
  { value: "branch", label: "Branch" },
  { value: "satellite", label: "Satellite" },
  { value: "online", label: "Online" },
  { value: "other", label: "Other" },
];

const campusPermissions = {
  create: P.CAMPUS_CREATE, update: P.CAMPUS_UPDATE, activate: P.CAMPUS_ACTIVATE, deactivate: P.CAMPUS_DEACTIVATE,
};

const campusFields: ResourceConfig["fields"] = [
  { name: "code", label: "Code", required: true, createOnly: true, maxLength: 32, hint: "Short unique code, e.g. MAIN. Cannot be changed later." },
  { name: "name", label: "Name", required: true, maxLength: 120 },
  { name: "campusType", label: "Campus type", type: "select", required: true, options: CAMPUS_TYPES },
  { name: "timezone", label: "Timezone", maxLength: 64, placeholder: "Asia/Kolkata", hint: "IANA name. Leave empty on a new campus to use the institution's timezone." },
  { name: "address", label: "Address line 1", maxLength: 200 },
  { name: "addressLine2", label: "Address line 2", maxLength: 200 },
  { name: "city", label: "City", maxLength: 100 },
  { name: "stateRegion", label: "State / region", maxLength: 100 },
  { name: "postalCode", label: "Postal code", maxLength: 30 },
  { name: "countryCode", label: "Country code", maxLength: 2, placeholder: "IN", hint: "Two letters (ISO 3166-1), e.g. IN." },
  { name: "contactEmail", label: "Contact email", type: "email", maxLength: 254 },
  { name: "contactPhone", label: "Contact phone", maxLength: 40, placeholder: "+91 44 1234 5678" },
];

function Campuses() {
  const invalidate = useInvalidate();
  const setPrimary = useMutation({
    mutationFn: (id: string) => api.post(`/campuses/${id}/set-primary`),
    onSuccess: () => {
      invalidate("/campuses");
      toast.success("Primary campus updated");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const config: ResourceConfig = {
    readPermission: P.CAMPUS_VIEW, managePermission: P.STRUCTURE_MANAGE, actionPermissions: campusPermissions,
    title: "Campuses", singular: "campus", endpoint: "/campuses", deletable: true, defaultSort: "name", wideForm: true, exportable: true,
    description: "Physical or operational campuses of the institution. Departments hang under a campus.",
    emptyDescription: "Create the first campus to start building your academic structure. The first campus becomes the primary campus.",
    breadcrumbSection: "Institution", dependents: true, historyEntity: "campus",
    detailPath: (r) => `/app/institution/campuses/${r.id}`,
    filters: [
      { name: "isPrimary", label: "Primary", options: [{ value: "true", label: "Primary only" }, { value: "false", label: "Not primary" }] },
      { name: "city", label: "City", text: true },
    ],
    columns: [
      {
        id: "name", header: "Campus", sortKey: "name",
        cell: (r) => (
          <span className="flex items-center gap-2">
            {strong(r.name)}
            {r.isPrimary && <Badge variant="primary">Primary</Badge>}
          </span>
        ),
      },
      { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
      { id: "city", header: "City", sortKey: "city", cell: (r) => dash(r.city) },
      { id: "country", header: "Country", sortKey: "countryCode", cell: (r) => dash(r.countryCode) },
      { id: "departments", header: "Departments", cell: (r) => r.departmentCount },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
      { id: "updated", header: "Updated", sortKey: "updatedAt", cell: (r) => formatDate(r.updatedAt) },
    ],
    fields: campusFields,
    rowActions: [
      {
        label: "Set as primary",
        icon: <Star />,
        permission: P.CAMPUS_SET_PRIMARY,
        when: (r: Row) => !r.isPrimary && r.status === "active",
        run: (r: Row) => setPrimary.mutate(r.id),
      },
    ],
  };
  return <ResourcePage config={config} />;
}

const departmentPermissions = {
  create: P.DEPARTMENT_CREATE, update: P.DEPARTMENT_UPDATE, activate: P.DEPARTMENT_ACTIVATE, deactivate: P.DEPARTMENT_DEACTIVATE,
};

const departments: ResourceConfig = {
  readPermission: P.DEPARTMENT_VIEW, managePermission: P.STRUCTURE_MANAGE, actionPermissions: departmentPermissions,
  title: "Departments", singular: "department", endpoint: "/departments", deletable: true, defaultSort: "name", wideForm: true, exportable: true,
  description: "Academic departments within a campus. Sub-departments are optional.",
  breadcrumbSection: "Institution", dependents: true, historyEntity: "department",
  detailPath: (r) => `/app/institution/departments/${r.id}`,
  filters: [{ name: "campusId", label: "Campus", optionsFrom: { endpoint: "/campuses", label: (r) => r.name } }],
  columns: [
    { id: "name", header: "Department", sortKey: "name", cell: (r) => strong(r.name) },
    { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
    { id: "campus", header: "Campus", sortKey: "campusName", cell: (r) => dash(r.campusName) },
    { id: "parent", header: "Parent", cell: (r) => dash(r.parentDepartmentName) },
    { id: "programs", header: "Programs", cell: (r) => r.programCount },
    { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    { id: "updated", header: "Updated", sortKey: "updatedAt", cell: (r) => formatDate(r.updatedAt) },
  ],
  fields: [
    { name: "campusId", label: "Campus", type: "select", required: true, createOnly: true, optionsFrom: { endpoint: "/campuses", label: code } },
    { name: "code", label: "Code", required: true, createOnly: true, maxLength: 32 },
    { name: "name", label: "Name", required: true, maxLength: 120 },
    {
      name: "parentDepartmentId", label: "Parent department (optional)", type: "select",
      hint: "Leave empty for a flat structure. Must be on the same campus.",
      optionsFrom: { endpoint: "/departments", label: code, params: (v) => (v.campusId === undefined ? {} : { campusId: v.campusId ?? "" }) },
    },
    { name: "contactEmail", label: "Department email", type: "email", maxLength: 254 },
    { name: "contactPhone", label: "Department phone", maxLength: 40 },
    { name: "description", label: "Description", type: "textarea", maxLength: 2000 },
  ],
};

export const campusDetail: DetailConfig = {
  endpoint: "/campuses", singular: "campus", listLabel: "Campuses", listPath: "/app/institution/campuses",
  dependents: true, historyEntity: "campus",
  badges: (r) => (r.isPrimary ? <Badge variant="primary">Primary campus</Badge> : null),
  summary: (r) => [
    { label: "Type", value: <span className="capitalize">{r.campusType}</span> },
    { label: "Timezone", value: r.timezone },
    { label: "Address", value: [r.address, r.addressLine2].filter(Boolean).join(", ") },
    { label: "City", value: r.city },
    { label: "State / region", value: r.stateRegion },
    { label: "Postal code", value: r.postalCode },
    { label: "Country", value: r.countryCode },
    { label: "Contact email", value: r.contactEmail },
    { label: "Contact phone", value: r.contactPhone },
    { label: "Departments", value: r.departmentCount },
  ],
};

export const departmentDetail: DetailConfig = {
  endpoint: "/departments", singular: "department", listLabel: "Departments", listPath: "/app/institution/departments",
  dependents: true, historyEntity: "department",
  summary: (r) => [
    { label: "Campus", value: r.campusName },
    { label: "Parent department", value: r.parentDepartmentName },
    { label: "Programs", value: r.programCount },
    { label: "Contact email", value: r.contactEmail },
    { label: "Contact phone", value: r.contactPhone },
    { label: "Description", value: r.description },
  ],
};

const DELIVERY_MODES = [
  { value: "on_campus", label: "On campus" },
  { value: "online", label: "Online" },
  { value: "hybrid", label: "Hybrid" },
];
const DURATION_UNITS = [
  { value: "years", label: "Years" },
  { value: "months", label: "Months" },
  { value: "semesters", label: "Semesters" },
];

const qualifications: ResourceConfig = {
  readPermission: P.QUALIFICATION_VIEW, managePermission: P.QUALIFICATION_MANAGE,
  actionPermissions: {
    create: P.QUALIFICATION_MANAGE, update: P.QUALIFICATION_MANAGE,
    activate: P.QUALIFICATION_MANAGE, deactivate: P.QUALIFICATION_MANAGE,
  },
  title: "Qualifications", singular: "qualification", endpoint: "/qualifications", deletable: true, defaultSort: "name", exportable: true,
  description: "The awards your programs can lead to. Add the qualifications your institution offers.",
  breadcrumbSection: "Institution", dependents: true, historyEntity: "qualification",
  filters: [{ name: "level", label: "Level", options: DEGREES }],
  columns: [
    {
      id: "name", header: "Qualification", sortKey: "name",
      cell: (r) => strong(r.name),
    },
    { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
    { id: "level", header: "Level", sortKey: "level", cell: (r) => <span className="capitalize">{r.level}</span> },
    { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
  ],
  fields: [
    { name: "code", label: "Code", required: true, createOnly: true, maxLength: 32, hint: "Short unique code, e.g. BPT. Cannot be changed later." },
    { name: "name", label: "Name", required: true, maxLength: 80, hint: "Default qualifications cannot be renamed." },
    { name: "level", label: "Level", type: "select", required: true, options: DEGREES },
  ],
};

const programPermissions = {
  create: P.PROGRAM_CREATE, update: P.PROGRAM_UPDATE, activate: P.PROGRAM_ACTIVATE, deactivate: P.PROGRAM_DEACTIVATE,
};

const durationText = (r: any) =>
  r.durationValue ? `${Number(r.durationValue)} ${r.durationUnit}` : `${r.durationSemesters} semesters`;

function Programs() {
  const [managing, setManaging] = React.useState<{ id: string; name: string } | null>(null);
  const config: ResourceConfig = {
    readPermission: P.PROGRAM_VIEW, managePermission: P.STRUCTURE_MANAGE, actionPermissions: programPermissions,
    title: "Programs", singular: "program", endpoint: "/programs", deletable: true, defaultSort: "name", wideForm: true, exportable: true,
    description: "Degree and diploma programs offered by a department, at one or more campuses.",
    breadcrumbSection: "Institution", dependents: true, historyEntity: "program",
    filters: [
      { name: "campusId", label: "Campus", optionsFrom: { endpoint: "/campuses", label: (r) => r.name } },
      { name: "departmentId", label: "Department", optionsFrom: { endpoint: "/departments", label: (r) => r.name } },
      { name: "qualificationId", label: "Qualification", optionsFrom: { endpoint: "/qualifications", label: (r) => r.name } },
      { name: "degreeLevel", label: "Level", options: DEGREES },
      { name: "deliveryMode", label: "Delivery", options: DELIVERY_MODES },
    ],
    columns: [
      { id: "name", header: "Program", sortKey: "name", cell: (r) => strong(r.name) },
      { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
      { id: "qualification", header: "Award", sortKey: "qualificationName", cell: (r) => dash(r.qualificationName) },
      { id: "dept", header: "Department", sortKey: "departmentName", cell: (r) => dash(r.departmentName) },
      { id: "campuses", header: "Campuses", cell: (r) => <span title={r.campusNames ?? ""}>{r.campusCount}</span> },
      { id: "duration", header: "Duration", cell: (r) => durationText(r) },
      { id: "delivery", header: "Delivery", sortKey: "deliveryMode", cell: (r) => <span className="capitalize">{String(r.deliveryMode).replace("_", " ")}</span> },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "departmentId", label: "Department", type: "select", required: true, createOnly: true, optionsFrom: { endpoint: "/departments", label: code } },
      { name: "code", label: "Code", required: true, createOnly: true, maxLength: 32 },
      { name: "name", label: "Name", required: true, maxLength: 200 },
      {
        name: "qualificationId", label: "Qualification / award", type: "select", required: true,
        optionsFrom: { endpoint: "/qualifications", label: (r) => r.name },
      },
      { name: "durationValue", label: "Duration", type: "number", min: 0.5, max: 100 },
      { name: "durationUnit", label: "Duration unit", type: "select", options: DURATION_UNITS, hint: "Required when a duration is entered." },
      { name: "durationSemesters", label: "Total semesters", type: "number", required: true, min: 1, max: 24 },
      { name: "deliveryMode", label: "Delivery mode", type: "select", required: true, options: DELIVERY_MODES },
      {
        name: "defaultCampusId", label: "Default campus (optional)", type: "select",
        optionsFrom: { endpoint: "/campuses", label: (r) => r.name },
        hint: "Must be a campus where the program is offered. New programs are offered at the department's campus; use Manage campuses to add more.",
      },
      { name: "effectiveStartDate", label: "Effective from", type: "date" },
      { name: "effectiveEndDate", label: "Effective until (optional)", type: "date" },
      { name: "description", label: "Description", type: "textarea", maxLength: 2000 },
    ],
    rowActions: [
      {
        label: "Manage campuses", icon: <Building2 />, permission: P.PROGRAM_UPDATE,
        run: (r: Row) => setManaging({ id: r.id, name: r.name }),
      },
    ],
    transformCreate: (p) => ({ ...p, durationSemesters: p.durationSemesters ?? 8 }),
  };
  return (
    <>
      <ResourcePage config={config} />
      <ProgramCampusesDialog program={managing} onClose={() => setManaging(null)} />
    </>
  );
}

function AcademicYears() {
  const invalidate = useInvalidate();
  const makeCurrent = useMutation({
    mutationFn: (id: string) => api.post(`/academic-years/${id}/set-current`),
    onSuccess: () => {
      invalidate("/academic-years");
      toast.success("Current academic year updated");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const lifecycle = useLifecycle({
    endpoint: "/academic-years", deletable: true, singular: "academic year", impactOnClose: true,
    perms: {
      draft: P.ACADEMIC_YEAR_UPDATE, schedule: P.ACADEMIC_YEAR_UPDATE, activate: P.ACADEMIC_YEAR_ACTIVATE,
      close: P.ACADEMIC_YEAR_CLOSE, reopen: P.ACADEMIC_YEAR_ACTIVATE,
    },
  });
  const config: ResourceConfig = {
    readPermission: P.ACADEMIC_YEAR_VIEW, managePermission: P.STRUCTURE_MANAGE,
    actionPermissions: { create: P.ACADEMIC_YEAR_CREATE, update: P.ACADEMIC_YEAR_UPDATE },
    title: "Academic years", singular: "academic year", endpoint: "/academic-years", defaultSort: "-startDate", exportable: true,
    description: "Academic years group semesters and batches. They never overlap, and exactly one active year is current.",
    breadcrumbSection: "Institution", historyEntity: "academic_year", statusActions: false, showStatusFilter: true,
    canEdit: (r) => r.status !== "closed",
    statusOptions: LIFECYCLE_OPTIONS,
    columns: [
      { id: "label", header: "Year", sortKey: "label", cell: (r) => strong(r.label) },
      { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
      { id: "start", header: "Starts", sortKey: "startDate", cell: (r) => formatDate(r.startDate) },
      { id: "end", header: "Ends", sortKey: "endDate", cell: (r) => formatDate(r.endDate) },
      { id: "current", header: "Current", cell: (r) => (r.isCurrent ? <StatusBadge status="active" /> : <span className="text-muted-foreground">—</span>) },
      { id: "semesters", header: "Semesters", cell: (r) => r.semesterCount },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "label", label: "Name", required: true, maxLength: 100, placeholder: "2026-2027" },
      { name: "code", label: "Code", createOnly: true, maxLength: 50, hint: "Optional: defaults to the name. Cannot be changed later." },
      { name: "startDate", label: "Start date", type: "date", required: true },
      { name: "endDate", label: "End date", type: "date", required: true },
      {
        name: "status", label: "Starting status", type: "select", createOnly: true,
        options: LIFECYCLE_OPTIONS.filter((o) => o.value !== "closed"),
        hint: "New years start as Draft. Later changes use the row actions.",
      },
    ],
    rowActions: [
      {
        label: "Make current", icon: <CheckCircle2 />, permission: P.ACADEMIC_YEAR_ACTIVATE,
        when: (r: Row) => !r.isCurrent && r.status === "active",
        run: (r: Row) => makeCurrent.mutate(r.id),
      },
      ...lifecycle.rowActions,
    ],
  };
  return (
    <>
      <ResourcePage config={config} />
      {lifecycle.dialog}
    </>
  );
}

const windowText = (start?: string, end?: string) => (start && end ? `${formatDate(start)} – ${formatDate(end)}` : null);

function Semesters() {
  const lifecycle = useLifecycle({
    endpoint: "/semesters", deletable: true, singular: "semester",
    perms: {
      draft: P.SEMESTER_UPDATE, schedule: P.SEMESTER_UPDATE, activate: P.SEMESTER_UPDATE,
      close: P.SEMESTER_CLOSE, reopen: P.SEMESTER_CLOSE,
    },
  });
  const yearOptions = {
    endpoint: "/academic-years", label: (r: any) => `${r.label} (${r.status})`, anyStatus: true,
    filter: (r: any) => r.status !== "closed",
  };
  const config: ResourceConfig = {
    readPermission: P.SEMESTER_VIEW, managePermission: P.STRUCTURE_MANAGE,
    actionPermissions: { create: P.SEMESTER_CREATE, update: P.SEMESTER_UPDATE },
    title: "Semesters", singular: "semester", endpoint: "/semesters", defaultSort: "startDate", wideForm: true, exportable: true,
    description: "Terms inside an academic year. Dates must fall within the year and never overlap.",
    breadcrumbSection: "Institution", historyEntity: "semester", dependents: true, editImpact: true, impactConfirmField: "confirmImpact",
    editImpactConfirmTitle: "Needs your confirmation if you change the dates",
    canEdit: (r) => r.status !== "closed",
    statusActions: false, showStatusFilter: true, statusOptions: LIFECYCLE_OPTIONS,
    filters: [{ name: "academicYearId", label: "Year", optionsFrom: { endpoint: "/academic-years", label: (r) => r.label } }],
    columns: [
      { id: "name", header: "Semester", sortKey: "name", cell: (r) => strong(r.name) },
      { id: "code", header: "Code", sortKey: "code", cell: (r) => r.code },
      { id: "number", header: "No.", sortKey: "number", cell: (r) => r.number },
      { id: "year", header: "Academic year", sortKey: "academicYearLabel", cell: (r) => dash(r.academicYearLabel) },
      { id: "start", header: "Starts", sortKey: "startDate", cell: (r) => formatDate(r.startDate) },
      { id: "end", header: "Ends", cell: (r) => formatDate(r.endDate) },
      { id: "registration", header: "Registration", cell: (r) => dash(windowText(r.registrationStartDate, r.registrationEndDate)) },
      { id: "exams", header: "Examinations", cell: (r) => dash(windowText(r.examinationStartDate, r.examinationEndDate)) },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "academicYearId", label: "Academic year", type: "select", required: true, createOnly: true, optionsFrom: yearOptions },
      { name: "number", label: "Sequence number", type: "number", required: true, createOnly: true, min: 1, max: 24 },
      { name: "code", label: "Code", createOnly: true, maxLength: 50, hint: "Optional: defaults to S<number>." },
      { name: "name", label: "Name", required: true, maxLength: 120 },
      { name: "startDate", label: "Start date", type: "date", required: true },
      { name: "endDate", label: "End date", type: "date", required: true },
      { name: "registrationStartDate", label: "Registration opens", type: "date" },
      { name: "registrationEndDate", label: "Registration closes", type: "date" },
      { name: "examinationStartDate", label: "Examinations start", type: "date" },
      { name: "examinationEndDate", label: "Examinations end", type: "date" },
      {
        name: "confirmImpact", label: "Confirm impact", type: "select", editOnly: true,
        options: [{ value: "true", label: "Yes, I understand students are affected" }],
        hint: "Only needed when students are enrolled and you change dates.",
      },
    ],
    rowActions: lifecycle.rowActions,
  };
  return (
    <>
      <ResourcePage config={config} />
      {lifecycle.dialog}
    </>
  );
}

const BATCH_STATUSES = [
  { value: "active", label: "Active" },
  { value: "closed", label: "Closed" },
];

const programLabel = (r: any) => `${r.name} (${r.code})`;
const yearRange = (r: any) =>
  r.admissionYear ? `${r.admissionYear}${r.expectedGraduationYear ? ` – ${r.expectedGraduationYear}` : ""}` : null;

function Batches() {
  // Batches are closed and reopened (never deactivated); the API authorizes against the batch.
  const lifecycle = useLifecycle({
    endpoint: "/batches", deletable: true, singular: "batch", impactOnClose: true,
    perms: {
      draft: P.BATCH_UPDATE, schedule: P.BATCH_UPDATE, activate: P.BATCH_UPDATE,
      close: P.BATCH_CLOSE, reopen: P.BATCH_CLOSE,
    },
  });
  const config: ResourceConfig = {
    readPermission: P.BATCH_VIEW, managePermission: P.STRUCTURE_MANAGE,
    actionPermissions: { create: P.BATCH_CREATE, update: P.BATCH_UPDATE },
    title: "Batches", singular: "batch", endpoint: "/batches", defaultSort: "name", wideForm: true, exportable: true,
    description: "A cohort of students admitted to a program at a campus. Closing a batch keeps its sections and students.",
    breadcrumbSection: "Institution", historyEntity: "batch", statusActions: false, showStatusFilter: true,
    statusOptions: BATCH_STATUSES,
    canEdit: (r) => r.status !== "closed",
    detailPath: (r) => `/app/institution/batches/${r.id}`,
    filters: [
      { name: "campusId", label: "Campus", optionsFrom: { endpoint: "/campuses", label: (r) => r.name } },
      { name: "departmentId", label: "Department", optionsFrom: { endpoint: "/departments", label: (r) => r.name } },
      { name: "programId", label: "Program", optionsFrom: { endpoint: "/programs", label: (r) => r.name } },
      { name: "academicYearId", label: "Year", optionsFrom: { endpoint: "/academic-years", label: (r) => r.label } },
      { name: "graduationYear", label: "Graduation year", text: true },
    ],
    columns: [
      {
        id: "name", header: "Batch", sortKey: "name",
        cell: (r) => (
          <span className="flex flex-col">
            {strong(r.name)}
            <span className="text-xs text-muted-foreground">{r.batchCode}</span>
          </span>
        ),
      },
      { id: "program", header: "Program", sortKey: "programName", cell: (r) => dash(r.programName) },
      { id: "campus", header: "Campus", sortKey: "campusName", cell: (r) => dash(r.campusName) },
      { id: "years", header: "Admission – graduation", sortKey: "admissionYear", cell: (r) => dash(yearRange(r)) },
      { id: "year", header: "Academic year", sortKey: "academicYearLabel", cell: (r) => dash(r.academicYearLabel) },
      { id: "students", header: "Students", cell: (r) => r.studentCount },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "programId", label: "Program", type: "select", required: true, createOnly: true, optionsFrom: { endpoint: "/programs", label: programLabel } },
      {
        name: "campusId", label: "Campus", type: "select", createOnly: true,
        optionsFrom: { endpoint: "/campuses", label: code },
        hint: "Optional: defaults to the program's default campus. The program must be offered at the campus.",
      },
      {
        name: "academicYearId", label: "Academic year (optional)", type: "select", createOnly: true,
        optionsFrom: { endpoint: "/academic-years", label: (r) => `${r.label} (${r.status})`, anyStatus: true, filter: (r) => r.status !== "closed" },
      },
      { name: "name", label: "Batch name", required: true, maxLength: 80, placeholder: "2025" },
      { name: "batchCode", label: "Batch code", maxLength: 50, hint: "Optional: defaults to <program code>-<name>. Must be unique." },
      { name: "admissionYear", label: "Admission year", type: "number", min: 1900, max: 2300, hint: "Defaults to the academic year's starting year." },
      { name: "expectedGraduationYear", label: "Expected graduation year", type: "number", min: 1900, max: 2300 },
      { name: "startDate", label: "Start date", type: "date" },
      { name: "expectedEndDate", label: "Expected end date", type: "date" },
    ],
    rowActions: lifecycle.rowActions,
  };
  return (
    <>
      <ResourcePage config={config} />
      {lifecycle.dialog}
    </>
  );
}

export const batchDetail: DetailConfig = {
  endpoint: "/batches", singular: "batch", listLabel: "Batches", listPath: "/app/institution/batches",
  dependents: true, historyEntity: "batch",
  summary: (r) => [
    { label: "Batch code", value: r.batchCode },
    { label: "Program", value: r.programName },
    { label: "Department", value: r.departmentName },
    { label: "Campus", value: r.campusName },
    { label: "Academic year", value: r.academicYearLabel },
    { label: "Admission year", value: r.admissionYear },
    { label: "Expected graduation year", value: r.expectedGraduationYear },
    { label: "Starts", value: r.startDate ? formatDate(r.startDate) : null },
    { label: "Expected end", value: r.expectedEndDate ? formatDate(r.expectedEndDate) : null },
    { label: "Sections", value: r.sectionCount },
    { label: "Students", value: r.studentCount },
  ],
};

const sections: ResourceConfig = {
  readPermission: P.SECTION_VIEW, managePermission: P.STRUCTURE_MANAGE,
  actionPermissions: {
    create: P.SECTION_CREATE, update: P.SECTION_UPDATE, activate: P.SECTION_ACTIVATE, deactivate: P.SECTION_DEACTIVATE,
  },
  title: "Sections", singular: "section", endpoint: "/sections", deletable: true, defaultSort: "name", exportable: true,
  description: "Class sections within a batch. Faculty are assigned to sections.",
  breadcrumbSection: "Institution", dependents: true, historyEntity: "section",
  filters: [
    { name: "campusId", label: "Campus", optionsFrom: { endpoint: "/campuses", label: (r) => r.name } },
    { name: "programId", label: "Program", optionsFrom: { endpoint: "/programs", label: (r) => r.name } },
    { name: "batchId", label: "Batch", optionsFrom: { endpoint: "/batches", label: (r) => `${r.programCode ?? ""} ${r.name}`.trim() } },
  ],
  columns: [
    {
      id: "name", header: "Section", sortKey: "name",
      cell: (r) => (
        <span className="flex flex-col">
          {strong(r.name)}
          <span className="text-xs text-muted-foreground">{r.code}</span>
        </span>
      ),
    },
    { id: "batch", header: "Batch", sortKey: "batchName", cell: (r) => dash(r.batchName) },
    { id: "program", header: "Program", sortKey: "programName", cell: (r) => dash(r.programName) },
    { id: "campus", header: "Campus", sortKey: "campusName", cell: (r) => dash(r.campusName) },
    { id: "students", header: "Students", cell: (r) => `${r.studentCount}${r.capacity ? ` / ${r.capacity}` : ""}` },
    { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
  ],
  fields: [
    { name: "batchId", label: "Batch", type: "select", required: true, createOnly: true, optionsFrom: { endpoint: "/batches", label: (r) => `${r.programName} · ${r.name}` } },
    { name: "name", label: "Section name", required: true, maxLength: 40, placeholder: "A" },
    { name: "code", label: "Section code", maxLength: 32, hint: "Optional: defaults to the name. Unique within the batch." },
    { name: "capacity", label: "Capacity", type: "number", min: 1, max: 1000, hint: "Leave empty for no limit." },
  ],
};

export const CampusesPage = Campuses;
export const DepartmentsPage = () => <ResourcePage config={departments} />;
export const ProgramsPage = Programs;
export const QualificationsPage = () => <ResourcePage config={qualifications} />;
export const AcademicYearsPage = AcademicYears;
export const SemestersPage = Semesters;
export const BatchesPage = Batches;
export const SectionsPage = () => <ResourcePage config={sections} />;

export { CalendarPage } from "./CalendarPage";
export { InstitutionProfilePage } from "./ProfilePage";
