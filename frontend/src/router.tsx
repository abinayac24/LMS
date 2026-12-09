import { createBrowserRouter, Navigate, Outlet } from "react-router-dom";
import { ComingSoon, Forbidden, NotFound, Splash } from "@/features/common/Pages";
import { ChangePasswordPage } from "@/features/auth/ChangePasswordPage";
import { homeFor, LoginPage } from "@/features/auth/LoginPage";
import { StaffDashboard, StudentDashboard, StudentProfilePage } from "@/features/dashboard/Dashboards";
import {
  AcademicYearsPage, BatchesPage, batchDetail, CalendarPage, campusDetail, CampusesPage, departmentDetail, DepartmentsPage,
  InstitutionProfilePage, ProgramsPage,
  QualificationsPage, SectionsPage, SemestersPage,
} from "@/features/institution/pages";
import { AssignmentsPage, RolesPage } from "@/features/people/AccessPages";
import { CategoriesPage } from "@/features/lms/CategoriesPage";
import { CourseBuilderPage } from "@/features/lms/builder/CourseBuilderPage";
import { AssignmentSubmissionsPage } from "@/features/lms/coursework/AssignmentSubmissionsPage";
import { NotificationsPage } from "@/features/notifications/NotificationsPage";
import { StaffCalendarPage, StudentCalendarPage } from "@/features/lms/coursework/CalendarPages";
import { CourseAssignmentsPage } from "@/features/lms/coursework/CourseAssignmentsPage";
import { CourseProgressPage } from "@/features/lms/progress/CourseProgressPage";
import { CoursesPage } from "@/features/lms/CoursesPage";
import { DatasetSetupPage } from "@/features/lms/DatasetSetupPage";
import { AuditPage } from "@/features/institution/AuditPage";
import { SettingsPage } from "@/features/institution/SettingsPage";
import { EmailSettingsPage } from "@/features/institution/EmailSettingsPage";
import { DetailPage } from "@/features/resource/DetailPage";
import { ImportPage } from "@/features/people/ImportPage";
import { FacultyPage, HeadsPage, OfficersPage, TrainersPage, UsersPage } from "@/features/people/StaffPages";
import { EnrollmentPage, StudentsPage } from "@/features/people/StudentPages";
import { AcceptInvitationPage } from "@/features/auth/AcceptInvitationPage";
import {
  InstitutionDetailPage, InstitutionsPage, PlatformAuditPage, PlatformDashboard, PlatformGuard, PlatformLoginPage,
} from "@/features/platform/PlatformPages";
import { PlatformEmailPage } from "@/features/platform/PlatformEmailPage";
import { PlatformQuarantinePage } from "@/features/platform/PlatformQuarantinePage";
import { PlatformLayout } from "@/layouts/PlatformLayout";
import { StaffLayout } from "@/layouts/StaffLayout";
import { CourseDetailPage } from "@/features/learning/CourseDetailPage";
import { LessonPage } from "@/features/learning/LessonPage";
import { MyLearningPage } from "@/features/learning/MyLearningPage";
import { StudentAssignmentPage } from "@/features/learning/StudentAssignmentPage";
import { StudentAssignmentsPage } from "@/features/learning/StudentAssignmentsPage";
import { StudentLayout } from "@/layouts/StudentLayout";
import { P } from "@/lib/permissions";
import { studentNav } from "@/navigation/nav";
import { useAuth } from "@/stores/authStore";

/** Route guard. UX only: every API call is authorized again on the server. */
function Guard({ portal, anyOf }: { portal?: "staff" | "student"; anyOf?: string[] }) {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  const can = useAuth((s) => s.can);
  if (status === "loading") return <Splash />;
  if (status !== "authenticated" || !session) return <Navigate to="/login" replace />;
  if (session.mustChangePassword) return <Navigate to="/change-password" replace />;
  if (portal && session.user.userType !== portal) return <Navigate to={homeFor(session.user.userType)} replace />;
  if (anyOf && !anyOf.some(can)) return <Forbidden />;
  return <Outlet />;
}

function Root() {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  if (status === "loading") return <Splash />;
  return <Navigate to={session ? homeFor(session.user.userType) : "/login"} replace />;
}

const guarded = (anyOf: string[], element: React.ReactNode, path: string) => ({
  path,
  element: <Guard anyOf={anyOf} />,
  children: [{ index: true, element }],
});

export const router = createBrowserRouter([
  { path: "/", element: <Root /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/change-password", element: <ChangePasswordPage /> },
  { path: "/accept-invitation", element: <AcceptInvitationPage /> },
  // Platform administration: a separate identity and token (see lib/platformApi.ts); the API enforces it.
  { path: "/platform/login", element: <PlatformLoginPage /> },
  {
    path: "/platform",
    element: <PlatformGuard><PlatformLayout /></PlatformGuard>,
    children: [
      { index: true, element: <PlatformDashboard /> },
      { path: "institutions", element: <InstitutionsPage /> },
      { path: "institutions/:id", element: <InstitutionDetailPage /> },
      { path: "email", element: <PlatformEmailPage /> },
      { path: "quarantine", element: <PlatformQuarantinePage /> },
      { path: "audit", element: <PlatformAuditPage /> },
      { path: "*", element: <NotFound /> },
    ],
  },
  {
    path: "/app",
    element: <Guard portal="staff" />,
    children: [
      {
        element: <StaffLayout />,
        children: [
          { index: true, element: <StaffDashboard /> },
          guarded([P.INSTITUTION_VIEW], <InstitutionProfilePage />, "institution/profile"),
          guarded([P.INSTITUTION_EMAIL_MANAGE], <EmailSettingsPage />, "institution/email-settings"),
          guarded([P.COURSE_CREATE], <DatasetSetupPage />, "institution/dataset-setup"),
          guarded([P.CAMPUS_VIEW], <CampusesPage />, "institution/campuses"),
          guarded([P.CAMPUS_VIEW], <DetailPage config={campusDetail} />, "institution/campuses/:id"),
          guarded([P.DEPARTMENT_VIEW], <DepartmentsPage />, "institution/departments"),
          guarded([P.DEPARTMENT_VIEW], <DetailPage config={departmentDetail} />, "institution/departments/:id"),
          guarded([P.PROGRAM_VIEW], <ProgramsPage />, "institution/programs"),
          guarded([P.QUALIFICATION_VIEW], <QualificationsPage />, "institution/qualifications"),
          guarded([P.ACADEMIC_YEAR_VIEW], <AcademicYearsPage />, "institution/academic-years"),
          guarded([P.SEMESTER_VIEW], <SemestersPage />, "institution/semesters"),
          guarded([P.BATCH_VIEW], <BatchesPage />, "institution/batches"),
          guarded([P.BATCH_VIEW], <DetailPage config={batchDetail} />, "institution/batches/:id"),
          guarded([P.SECTION_VIEW], <SectionsPage />, "institution/sections"),
          guarded([P.CALENDAR_READ], <CalendarPage />, "institution/calendar"),
          guarded([P.SETTINGS_VIEW], <SettingsPage />, "institution/settings"),
          guarded([P.AUDIT_READ], <AuditPage />, "institution/audit"),
          guarded([P.USER_READ], <UsersPage />, "people/users"),
          guarded([P.STUDENT_READ], <StudentsPage />, "people/students"),
          guarded([P.FACULTY_READ], <FacultyPage />, "people/faculty"),
          guarded([P.TRAINER_READ], <TrainersPage />, "people/trainers"),
          guarded([P.OFFICER_READ], <OfficersPage />, "people/placement-officers"),
          guarded([P.HEAD_READ], <HeadsPage />, "people/department-heads"),
          guarded([P.ENROLLMENT_READ], <EnrollmentPage />, "people/enrollment"),
          guarded([P.IMPORT_MANAGE], <ImportPage />, "people/import"),
          guarded([P.ROLE_READ], <RolesPage />, "access/roles"),
          guarded([P.ROLE_READ], <AssignmentsPage />, "access/assignments"),
          guarded([P.COURSE_VIEW], <CoursesPage />, "lms/courses"),
          guarded([P.COURSE_VIEW], <CourseBuilderPage />, "lms/courses/:courseId/content"),
          guarded([P.COURSE_VIEW], <CourseProgressPage />, "lms/courses/:courseId/progress"),
          guarded([P.COURSE_VIEW], <CourseAssignmentsPage />, "lms/courses/:courseId/assignments"),
          guarded([P.COURSE_CONTENT_MANAGE], <AssignmentSubmissionsPage />, "lms/courses/:courseId/assignments/:assignmentId/submissions"),
          guarded([P.COURSE_VIEW], <StaffCalendarPage />, "lms/calendar"),
          { path: "notifications", element: <NotificationsPage /> },
          guarded([P.COURSE_CATEGORY_MANAGE], <CategoriesPage />, "lms/categories"),
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
  {
    path: "/student",
    element: <Guard portal="student" />,
    children: [
      {
        element: <StudentLayout />,
        children: [
          { index: true, element: <StudentDashboard /> },
          { path: "profile", element: <StudentProfilePage /> },
          { path: "calendar", element: <StudentCalendarPage /> },
          { path: "notifications", element: <NotificationsPage /> },
          { path: "learning", element: <MyLearningPage /> },
          { path: "learning/:courseId", element: <CourseDetailPage /> },
          { path: "learning/:courseId/lessons/:lessonId", element: <LessonPage /> },
          { path: "assignments", element: <StudentAssignmentsPage /> },
          { path: "assignments/:assignmentId", element: <StudentAssignmentPage /> },
          ...studentNav
            .filter((i) => i.soon)
            .map((i) => ({ path: i.to.replace("/student/", ""), element: <ComingSoon title={i.label} /> })),
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
  { path: "*", element: <NotFound /> },
]);
