/**
 * Student Portal routes (built with VITE_PORTAL=student, see main.tsx).
 *
 * Only student sign-in, invitation activation, password change and the student area exist here:
 * no /app (staff) and no /platform routes are part of this bundle. Guards are UX only; the API
 * refuses non-student accounts on this portal (X-Portal: student) and enforces the first-login
 * password change on every request.
 */
import { createBrowserRouter, Navigate, Outlet, useLocation, useParams } from "react-router-dom";
import { levelForPath } from "@/lib/planAccess";
import { normalizeTenantSlug } from "@/lib/api";
import { AcceptInvitationPage } from "@/features/auth/AcceptInvitationPage";
import { ChangePasswordPage } from "@/features/auth/ChangePasswordPage";
import { LoginPage } from "@/features/auth/LoginPage";
import { ComingSoon, FeatureUnavailable, NotFound, Splash } from "@/features/common/Pages";
import { StudentDashboard, StudentProfilePage } from "@/features/dashboard/Dashboards";
import { StudentCalendarPage } from "@/features/lms/coursework/CalendarPages";
import { CourseDetailPage } from "@/features/learning/CourseDetailPage";
import { LessonPage } from "@/features/learning/LessonPage";
import { MyLearningPage } from "@/features/learning/MyLearningPage";
import { StudentAssignmentPage } from "@/features/learning/StudentAssignmentPage";
import { StudentAssignmentsPage } from "@/features/learning/StudentAssignmentsPage";
import { AttemptPage } from "@/features/assessments/student/AttemptPage";
import { AttemptResultPage } from "@/features/assessments/student/AttemptResultPage";
import { MyProgressPage } from "@/features/assessments/student/MyProgressPage";
import { StudentAssessmentDetailPage } from "@/features/assessments/student/StudentAssessmentDetailPage";
import { StudentAssessmentsPage } from "@/features/assessments/student/StudentAssessmentsPage";
import { NotificationsPage } from "@/features/notifications/NotificationsPage";
import { StudentLayout } from "@/layouts/StudentLayout";
import { studentNav } from "@/navigation/nav";
import { useAuth } from "@/stores/authStore";

function StudentGuard() {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  const location = useLocation();
  if (status === "loading") return <Splash />;
  if (status !== "authenticated" || !session) return <Navigate to="/login" replace />;
  if (session.mustChangePassword) return <Navigate to="/change-password" replace />;
  if (session.user.userType !== "student") return <Navigate to="/login" replace />;
  if (levelForPath(session.entitlements?.featureAccess, location.pathname) === "hidden") return <FeatureUnavailable />;
  return <Outlet />;
}

function TenantShortcut() {
  const { tenant } = useParams();
  if (!import.meta.env.DEV || !tenant || !normalizeTenantSlug(tenant)) return <NotFound />;
  return <Navigate to={`/login/${tenant}`} replace />;
}

function Root() {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  if (status === "loading") return <Splash />;
  return <Navigate to={session ? "/student" : "/login"} replace />;
}

export const router = createBrowserRouter([
  { path: "/", element: <Root /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/login/:tenant", element: <LoginPage /> },
  { path: "/change-password", element: <ChangePasswordPage /> },
  { path: "/accept-invitation", element: <AcceptInvitationPage /> },
  // Development shortcut: /<institution-code> -> /login/<institution-code>.
  { path: "/:tenant", element: <TenantShortcut /> },
  {
    path: "/student",
    element: <StudentGuard />,
    children: [
      {
        // the attempt screen is full screen on purpose (no sidebar to navigate away to by accident)
        path: "assessments/attempt/:attemptId", element: <AttemptPage />,
      },
      {
        element: <StudentLayout />,
        children: [
          { index: true, element: <StudentDashboard /> },
          { path: "profile", element: <StudentProfilePage /> },
          { path: "notifications", element: <NotificationsPage /> },
          { path: "calendar", element: <StudentCalendarPage /> },
          { path: "learning", element: <MyLearningPage /> },
          { path: "learning/:courseId", element: <CourseDetailPage /> },
          { path: "learning/:courseId/lessons/:lessonId", element: <LessonPage /> },
          { path: "assessments", element: <StudentAssessmentsPage /> },
          { path: "assessments/:assessmentId", element: <StudentAssessmentDetailPage /> },
          { path: "assessments/attempt/:attemptId/result", element: <AttemptResultPage /> },
          { path: "progress", element: <MyProgressPage /> },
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
