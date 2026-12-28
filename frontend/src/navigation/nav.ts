import {
  BarChart3, BookOpen, ClipboardCheck, Briefcase, Building2, CalendarDays, ClipboardList, Code2, GraduationCap, KeyRound, Landmark,
  Layers, LayoutDashboard, type LucideIcon, Mail, MessagesSquare, School, Settings2, ShieldCheck, Upload, UserCog, UserRound,
  Users, UsersRound, Database, Dumbbell, CreditCard, Receipt, Home, Network, ListChecks, History, Award, SlidersHorizontal,
} from "lucide-react";
import { P } from "@/lib/permissions";
import type { SessionRole } from "@/stores/authStore";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  /** Visible when the user holds ANY of these (UI only; the API enforces access). */
  anyOf?: string[];
  end?: boolean;
  soon?: boolean;
}
/** A collapsible sub-menu nested inside a group (e.g. Academic Setup). */
export interface NavSection {
  label: string;
  icon: LucideIcon;
  items: NavItem[];
}
export type NavEntry = NavItem | NavSection;
export const isSection = (e: NavEntry): e is NavSection => "items" in e;

export interface NavGroup {
  label?: string;
  /** Group heading expands/collapses its entries. */
  collapsible?: boolean;
  icon?: LucideIcon;
  items: NavEntry[];
}

/* ---------------------------------------------------------------- Admin */
export const adminNav: NavGroup[] = [
  { items: [{ label: "Dashboard", to: "/app", icon: LayoutDashboard, end: true, anyOf: [P.DASHBOARD_VIEW] }] },
  {
    label: "Institution",
    collapsible: true,
    icon: Landmark,
    items: [
      { label: "Profile", to: "/app/institution/profile", icon: Landmark, anyOf: [P.INSTITUTION_VIEW] },
      { label: "Campuses", to: "/app/institution/campuses", icon: Building2, anyOf: [P.CAMPUS_VIEW] },
      { label: "Departments", to: "/app/institution/departments", icon: Network, anyOf: [P.DEPARTMENT_VIEW] },
      { label: "Programs", to: "/app/institution/programs", icon: GraduationCap, anyOf: [P.PROGRAM_VIEW] },
      {
        label: "Academic Setup",
        icon: CalendarDays,
        items: [
          { label: "Qualifications", to: "/app/institution/qualifications", icon: Award, anyOf: [P.QUALIFICATION_VIEW] },
          { label: "Academic years", to: "/app/institution/academic-years", icon: CalendarDays, anyOf: [P.ACADEMIC_YEAR_VIEW] },
          { label: "Semesters", to: "/app/institution/semesters", icon: ListChecks, anyOf: [P.SEMESTER_VIEW] },
          { label: "Batches", to: "/app/institution/batches", icon: Layers, anyOf: [P.BATCH_VIEW] },
          { label: "Sections", to: "/app/institution/sections", icon: School, anyOf: [P.SECTION_VIEW] },
          { label: "Academic calendar", to: "/app/institution/calendar", icon: CalendarDays, anyOf: [P.CALENDAR_READ] },
        ],
      },
      {
        label: "Administration",
        icon: Settings2,
        items: [
          { label: "Staff users", to: "/app/people/users", icon: Users, anyOf: [P.USER_READ] },
          { label: "Faculty", to: "/app/people/faculty", icon: UsersRound, anyOf: [P.FACULTY_READ] },
          { label: "Trainers", to: "/app/people/trainers", icon: Dumbbell, anyOf: [P.TRAINER_READ] },
          { label: "Dataset setup", to: "/app/institution/dataset-setup", icon: Database, anyOf: [P.COURSE_CREATE] },
          { label: "Email settings", to: "/app/institution/email-settings", icon: Mail, anyOf: [P.INSTITUTION_EMAIL_MANAGE] },
          { label: "My plan", to: "/app/plan", icon: CreditCard, anyOf: [P.PLAN_VIEW] },
          { label: "Billing", to: "/app/billing", icon: Receipt, anyOf: [P.PLAN_VIEW] },
          { label: "Settings", to: "/app/institution/settings", icon: SlidersHorizontal, anyOf: [P.SETTINGS_VIEW] },
          { label: "Audit history", to: "/app/institution/audit", icon: History, anyOf: [P.AUDIT_READ] },
        ],
      },
    ],
  },
  {
    label: "People",
    collapsible: true,
    icon: Users,
    items: [
      { label: "Students", to: "/app/people/students", icon: UserRound, anyOf: [P.STUDENT_READ] },
      { label: "Department heads", to: "/app/people/department-heads", icon: UserCog, anyOf: [P.HEAD_READ] },
      { label: "Enrollment", to: "/app/people/enrollment", icon: ClipboardList, anyOf: [P.ENROLLMENT_READ] },
    ],
  },
  {
    label: "Access",
    collapsible: true,
    icon: ShieldCheck,
    items: [
      { label: "Roles & permissions", to: "/app/access/roles", icon: ShieldCheck, anyOf: [P.ROLE_READ] },
      { label: "Role assignments", to: "/app/access/assignments", icon: KeyRound, anyOf: [P.ROLE_READ] },
    ],
  },
  {
    label: "Placement",
    collapsible: true,
    icon: Briefcase,
    items: [
      { label: "Placement officers", to: "/app/people/placement-officers", icon: Briefcase, anyOf: [P.OFFICER_READ] },
    ],
  },
  {
    label: "Learning",
    collapsible: true,
    icon: BookOpen,
    items: [
      { label: "All courses", to: "/app/lms/courses", icon: BookOpen, anyOf: [P.COURSE_VIEW] },
      { label: "Coursework calendar", to: "/app/lms/calendar", icon: CalendarDays, anyOf: [P.COURSE_VIEW] },
      { label: "Assessments", to: "/app/lms/assessments", icon: ClipboardCheck, anyOf: [P.ASSESSMENT_READ] },
      { label: "Question bank", to: "/app/lms/question-bank", icon: ListChecks, anyOf: [P.ASSESSMENT_READ] },
      { label: "Categories", to: "/app/lms/categories", icon: Layers, anyOf: [P.COURSE_CATEGORY_MANAGE] },
    ],
  },
];

/* -------------------------------------------------------------- Faculty */
export const facultyNav: NavGroup[] = [
  {
    items: [
      { label: "Dashboard", to: "/app", icon: LayoutDashboard, end: true, anyOf: [P.DASHBOARD_VIEW] },
      { label: "My courses", to: "/app/lms/courses", icon: BookOpen, anyOf: [P.COURSE_VIEW] },
      { label: "Coursework calendar", to: "/app/lms/calendar", icon: CalendarDays, anyOf: [P.COURSE_VIEW] },
      { label: "Assessments", to: "/app/lms/assessments", icon: ClipboardCheck, anyOf: [P.ASSESSMENT_READ] },
      { label: "Question bank", to: "/app/lms/question-bank", icon: ListChecks, anyOf: [P.ASSESSMENT_READ] },
      { label: "My sections", to: "/app/institution/sections", icon: School, anyOf: [P.SECTION_VIEW] },
      { label: "My students", to: "/app/people/students", icon: UserRound, anyOf: [P.STUDENT_READ] },
      { label: "Academic calendar", to: "/app/institution/calendar", icon: CalendarDays, anyOf: [P.CALENDAR_READ] },
    ],
  },
];

/* -------------------------------------------------------------- Student */
export const studentNav: NavItem[] = [
  { label: "Home", to: "/student", icon: Home, end: true },
  { label: "My Learning", to: "/student/learning", icon: BookOpen },
  { label: "Assignments", to: "/student/assignments", icon: ClipboardCheck },
  { label: "Training", to: "/student/training", icon: Dumbbell, soon: true },
  { label: "Practice", to: "/student/practice", icon: ListChecks, soon: true },
  { label: "Coding", to: "/student/coding", icon: Code2, soon: true },
  { label: "Assessments", to: "/student/assessments", icon: ClipboardList },
  { label: "Communication", to: "/student/communication", icon: MessagesSquare, soon: true },
  { label: "My Progress", to: "/student/progress", icon: BarChart3 },
  { label: "Career & Placement", to: "/student/career", icon: Briefcase, soon: true },
  { label: "Calendar", to: "/student/calendar", icon: CalendarDays },
  { label: "Profile", to: "/student/profile", icon: Settings2 },
];

/** The same destinations as ``studentNav``, organised for the sidebar. */
export const studentNavGroups: { label: string; items: NavItem[] }[] = (() => {
  const byLabel = new Map(studentNav.map((i) => [i.label, i]));
  const pick = (...labels: string[]) => labels.map((l) => byLabel.get(l)).filter((i): i is NavItem => !!i);
  return [
    { label: "Overview", items: pick("Home", "My Learning") },
    { label: "Academics", items: pick("Assignments", "Assessments", "Training") },
    { label: "Development", items: pick("Practice", "Coding") },
    { label: "Student Services", items: pick("Communication", "Career & Placement") },
    { label: "Personal", items: pick("My Progress", "Calendar", "Profile") },
  ];
})();

const ADMIN_TYPE_ROLES = new Set([
  "institution_admin", "academic_admin", "campus_admin", "department_head", "training_head", "assessment_admin",
  "placement_officer", "auditor",
]);

/** Faculty/trainer-only staff get the focused faculty navigation; everyone else the full one. */
export function staffNavFor(roles: SessionRole[]): NavGroup[] {
  const keys = roles.map((r) => r.key);
  const adminLike = keys.some((k) => ADMIN_TYPE_ROLES.has(k));
  const teaching = keys.some((k) => k === "faculty" || k === "trainer" || k === "student_coordinator");
  return teaching && !adminLike ? facultyNav : adminNav;
}

export function filterGroups(
  groups: NavGroup[],
  can: (p: string) => boolean,
  hidden: (to: string) => boolean = () => false,
): NavGroup[] {
  const allowed = (i: NavItem) => (!i.anyOf || i.anyOf.some(can)) && !hidden(i.to);
  return groups
    .map((g) => ({
      ...g,
      items: g.items
        .map((e): NavEntry => (isSection(e) ? { ...e, items: e.items.filter(allowed) } : e))
        .filter((e) => (isSection(e) ? e.items.length > 0 : allowed(e))),
    }))
    .filter((g) => g.items.length > 0);
}
