// All routes (react-router 7, data router). Deep links work for every page; a signed-out visitor
// is sent to /login?next=<path> and comes back after signing in. The token never enters a URL.
import { createBrowserRouter, createMemoryRouter, Navigate, type RouteObject } from "react-router";

import { AcceptInvitationRoute } from "@/app/AcceptInvitationRoute";
import { LoginRoute } from "@/app/LoginRoute";
import { AppShell } from "@/layouts/AppShell";
import { DashboardPage } from "@/modules/dashboard/DashboardPage";
import { NotificationsPage } from "@/modules/notifications/NotificationsPage";
import { InvitationsPage } from "@/modules/platform-users/InvitationsPage";
import { UserDetailPage } from "@/modules/platform-users/UserDetailPage";
import { UsersPage } from "@/modules/platform-users/UsersPage";
import { CreateOrganizationPage } from "@/modules/organizations/CreateOrganizationPage";
import { OrganizationDetailPage } from "@/modules/organizations/OrganizationDetailPage";
import { OrganizationEditPage } from "@/modules/organizations/OrganizationEditPage";
import { OrganizationsPage } from "@/modules/organizations/OrganizationsPage";
import { MODULES, type ModuleDefinition } from "@/modules/registry";
import { AuthorizationHistoryPage } from "@/modules/roles/AuthorizationHistoryPage";
import { PermissionCatalogPage } from "@/modules/roles/PermissionCatalogPage";
import { RoleDetailPage } from "@/modules/roles/RoleDetailPage";
import { RoleFormPage } from "@/modules/roles/RoleFormPage";
import { RolesPage } from "@/modules/roles/RolesPage";
import { NotFoundPage } from "@/pages/system/NotFoundPage";
import { PlaceholderPage } from "@/pages/system/PlaceholderPage";
import { RequireAuth, RequirePermission } from "@/routes/guards";

function guarded(anyOf: readonly string[], element: React.ReactNode) {
  return <RequirePermission anyOf={anyOf}>{element}</RequirePermission>;
}

function placeholderRoute(module: ModuleDefinition): RouteObject {
  return {
    path: module.path.slice(1),
    handle: { crumb: module.title },
    element: guarded(module.anyOf, <PlaceholderPage module={module} />),
  };
}

const placeholders: RouteObject[] = MODULES.filter((module) => module.status === "placeholder").map(
  placeholderRoute,
);

export const routes: RouteObject[] = [
  { path: "/accept-invitation", element: <AcceptInvitationRoute /> },
  { path: "/login", element: <LoginRoute /> },
  {
    path: "/",
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      {
        path: "dashboard",
        handle: { crumb: "Dashboard" },
        element: guarded(["dashboard.view"], <DashboardPage />),
      },
      {
        path: "organizations",
        children: [
          {
            index: true,
            handle: { crumb: "Organizations" },
            element: guarded(["organization.view_all"], <OrganizationsPage />),
          },
          {
            path: "new",
            handle: { crumb: "Create organization" },
            element: guarded(["organization.create"], <CreateOrganizationPage />),
          },
          {
            path: ":orgId",
            handle: { crumb: "Organization details" },
            element: guarded(["organization.view_all"], <OrganizationDetailPage />),
          },
          {
            path: ":orgId/edit",
            handle: { crumb: "Edit organization" },
            element: guarded(["organization.update"], <OrganizationEditPage />),
          },
        ],
      },
      {
        path: "platform-users",
        children: [
          {
            index: true,
            handle: { crumb: "Users" },
            element: guarded(["user.view_all"], <UsersPage />),
          },
          {
            path: "invitations",
            handle: { crumb: "Invitations" },
            element: guarded(["invitation.view_all"], <InvitationsPage />),
          },
          {
            path: ":userId",
            handle: { crumb: "User details" },
            element: guarded(["user.view_all"], <UserDetailPage />),
          },
        ],
      },
      {
        path: "roles",
        children: [
          {
            index: true,
            handle: { crumb: "Roles" },
            element: guarded(["role.view_all"], <RolesPage />),
          },
          {
            path: "new",
            handle: { crumb: "Create role" },
            element: guarded(["role.create"], <RoleFormPage />),
          },
          {
            path: ":roleId",
            handle: { crumb: "Role details" },
            element: guarded(["role.view_all"], <RoleDetailPage />),
          },
          {
            path: ":roleId/edit",
            handle: { crumb: "Edit role" },
            element: guarded(["role.update"], <RoleFormPage />),
          },
        ],
      },
      {
        path: "permissions",
        handle: { crumb: "Permission catalog" },
        element: guarded(["role.view_all"], <PermissionCatalogPage />),
      },
      {
        path: "authorization-history",
        handle: { crumb: "Authorization history" },
        element: guarded(["audit_event.view_all"], <AuthorizationHistoryPage />),
      },
      {
        path: "notifications",
        handle: { crumb: "Notification Management" },
        element: guarded(["notification.view_settings"], <NotificationsPage />),
      },
      ...placeholders,
      { path: "*", handle: { crumb: "Not found" }, element: <NotFoundPage /> },
    ],
  },
];

export function createAppRouter() {
  return createBrowserRouter(routes);
}

// Tests render the same route table at a chosen address.
export function createTestRouter(initialEntries: string[]) {
  return createMemoryRouter(routes, { initialEntries });
}
