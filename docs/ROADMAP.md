# AgnoHire LMS - Implementation Roadmap

This document records the official phased development plan for AgnoHire LMS.

## Overview
- **Phases 0–3:** Complete and verified (Foundation, Database RLS, Authentication/RBAC, and Super Admin Platform Shell).
- **Phase 4 (Organization Management):** Slices 1–3 Complete and verified (Database profile/CRM schema, Platform APIs, and Super Admin Frontend modules 2 & 5). Option C onboarding holding screen in progress.
- **Phases 5–10:** Phased implementation sequence as planned.

---

## Phase Sequence

### Phase 4: Organization Management (Module 2 & Module 5)
- **Super Admin Organization Management (Module 2):**
  - Organization list with server-side pagination, search, and status filters.
  - Create Organization form (requires organization code, name, and first admin email per ADR-0015).
  - Organization detail tabs: Overview, Profile, Administrators, Workspaces (list/metadata view), and Audit History.
  - Organization activate and suspend actions with confirmation dialogs and audit logging.
- **Customer Management (Module 5):**
  - CRM / Customer Success view over canonical organization records (no duplicate identity).
- **Tenant Onboarding Vertical Slice (Option C):**
  - First organization admin invitation issued via Super Admin platform routes.
  - Tenant invitation acceptance page (`/accept-invitation`).
  - Tenant sign-in page.
  - "Organization portal coming soon" holding page for signed-in organization administrators.
  - *Boundary:* No organization-level tenant API routes and no organization tenant context (ADR-0027 remains in force until Phase 5).

### Phase 5: Workspace and Institution Provisioning & Organization Admin Tenant Routes
- Workspace Management (Module 3) and Institution Management (Module 4) in Super Admin portal.
- Workspace creation (Super Admin and Organization Admin, quota/license enforced, atomic institution creation per ADR-0009).
- Organization-admin tenant routes under `/api/v1/organizations/{organization_id}/...` (fulfilling ADR-0027).
- Full tenant context dependency for organization scope, organization-scoped invitations, and role assignments.
- Policy simulation / dry-run permission evaluation engine.

### Phase 6: Academic Structure
- Workspace-level management of educational domain entities: Campuses, Departments, Programs, Academic Years, Semesters, Batches, Sections.
- Strict workspace-level ownership per ADR-0013.

### Phase 7: Commercial Administration
- Product and Module Management (Module 6).
- License Management (Module 7).
- Subscription and Billing Management (Module 8).
- Usage and Quota Management (Module 9).

### Phase 8: Platform Configuration, Integrations and Notifications
- Tenant Configuration (Module 12: regional settings, custom domains, branding).
- Integration Management (Module 13: LTI 1.3, Moodle/Iomad, Kaltura, H5P).
- Full Notification Management (Module 14: email/SMS templates, delivery logs, retry handling).

### Phase 9: Governance and Analytics
- Platform Analytics (Module 15: cross-workspace aggregated SaaS metrics).
- Audit and Security Management (Module 16: immutable security event viewer).
- Support Management (Module 17: scoped, time-limited, audited support access per ADR-0011).

### Phase 10: Infrastructure Operations
- System Monitoring and Configuration (Module 18).
- Operational alerts, backup, and log retention.

### Subsequent Phases: Native LMS & External Integrations
- **Native LMS:** Courses, Subjects, Topics, Lessons, Learning Content, Assessments, Question Bank, Coding Practice, Communication Development, Student Portal, Teacher Portal.
- **External Integrations:** LTI 1.3, Moodle/Iomad, Kaltura, H5P, OpenStax.

---

## Prerequisite Security Gates
- **MFA (TOTP) and Password Reset:** Must be scheduled and fully implemented before onboarding real customer accounts.
- **Trusted-Proxy IP Resolution:** Direct peer IP is currently used; trusted-proxy resolution must be added before placing behind an external reverse proxy.

