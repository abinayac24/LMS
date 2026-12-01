AGNOHIRE LMS — COMPLETE PROJECT KNOWLEDGE TRANSFER & DEVELOPMENT CONTEXT
1. Project Overview

We are developing AgnoHire LMS, a multi-tenant Learning Management System (LMS) designed to provide educational institutions and organizations with a complete platform for teaching, learning, assessments, coding practice, communication development, academic administration, and external learning integrations.

The platform must support multiple organizations, with each organization able to manage one or more independent workspaces.

The system must provide:

A complete native LMS experience.
Organization and workspace administration.
Institution and academic administration.
Student, teacher, and administrator portals.
Course and learning-content management.
Assessment creation, delivery, and evaluation.
Coding practice and programming assessments.
Communication and interview preparation.
Learning analytics and reporting.
Optional external LMS and learning-content integrations.
A centralized Super Admin portal for managing the entire SaaS platform.
Core product principle

AgnoHire LMS must work independently as a complete LMS without requiring customers to connect external platforms.

External platforms such as Moodle, Kaltura, H5P, and other learning providers must remain optional integrations. Customers should be able to use native AgnoHire LMS capabilities even when no external integration is configured.

2. Technology Stack

The following is the current technology direction.

Layer	Technology	Status
Frontend	React.js	Required
UI Components	shadcn/ui	Required
Styling	Tailwind CSS	Recommended
Backend	Python	Required
Backend Framework	FastAPI	Recommended; confirmation pending
Database	PostgreSQL	Required
Database Security	PostgreSQL Row-Level Security (RLS)	Required
ORM	SQLAlchemy	Recommended
Database Migrations	Alembic	Recommended
Cache	Redis	Required
API Architecture	REST API	Required
API Documentation	OpenAPI / Swagger	Required
Authentication	Token-based authentication	Architecture to finalize
Authorization	RBAC + ABAC + resource-level authorization	Required
Background Processing	Background job/worker architecture	Required
File Storage	Object storage with tenant-aware isolation	Required
Deployment	Containerized deployment	Recommended
Important technology rules
Use React and shadcn/ui for the frontend.
Use Python for backend development.
Use PostgreSQL as the primary relational database.
Enforce workspace isolation through PostgreSQL RLS and backend tenant-context validation.
Use Redis for caching, queues, and other appropriate high-performance operations.
Use REST APIs with consistent API versioning.
Generate and maintain OpenAPI documentation.
Do not introduce additional frameworks, databases, or infrastructure without explaining why they are necessary.
Keep the architecture modular and maintainable.
Prefer a modular monolith initially rather than introducing unnecessary microservices.
3. Multi-Tenant Architecture

This is one of the most important architectural requirements.

3.1 Tenant hierarchy

The platform must follow this hierarchy:

Organization → Workspace → Institution

An organization can contain multiple workspaces.

Each workspace is an independent operational LMS environment.

An institution represents the educational entity operating within a workspace.

Example

ABC Education Group is an organization.

It may contain:

ABC Engineering College Workspace
ABC Arts and Science College Workspace
ABC Polytechnic Workspace

Each workspace can contain its corresponding institution and academic structure.

3.2 Organization

An organization represents the top-level SaaS customer or customer group.

Responsibilities:

Organization profile.
Legal and business information.
Organization code.
Primary contact.
Organization administrators.
Associated workspaces.
Subscription ownership.
Organization-level configuration.
Commercial and billing information.
Organization status.
Audit history.

An organization can own multiple workspaces.

Organization membership does not automatically provide access to all workspace data.

3.3 Workspace

A workspace is the primary security and data-isolation boundary.

Responsibilities:

Workspace profile.
Workspace administrators.
Workspace users and memberships.
Workspace configuration.
Enabled modules.
License entitlements.
Workspace-specific integrations.
Timezone and locale.
Domain configuration.
Storage and usage limits.
Workspace-level security policies.
Audit history.

Every workspace must operate independently.

A user belonging to Workspace A must not be able to access Workspace B's data by default, even if both workspaces belong to the same organization.

Workspace isolation must be enforced at the database, backend, API, cache, storage, and integration levels.

3.4 Institution

An institution represents the actual educational organization operating inside a workspace.

Responsibilities:

Institution name and code.
Institution type.
Accreditation details.
Institution profile.
Campus management.
Department management.
Program/course structure.
Academic years.
Semesters.
Batches.
Sections.
Academic configuration.

An institution is an educational-domain entity, not the primary security boundary.

Recommended database relationship
One organization can have multiple workspaces.
One workspace can support one or more institutions in the database design.
Initially, the application may enforce one primary institution per workspace.
Multiple-institution support should not require redesigning the database.
3.5 Recommended database foundation

Core tables:

organizations
workspaces
institutions
campuses
departments
programs
academic_years
semesters
batches
sections
users
organization_memberships
workspace_memberships
roles
permissions
role_permissions
subscriptions
licenses
entitlements

Tenant-scoped tables should contain the required organization and workspace identifiers.

Example:

organizations:

id
name
code
type
status
created_at
updated_at

workspaces:

id
organization_id
name
code
status
timezone
created_at
updated_at

institutions:

id
organization_id
workspace_id
name
institution_type
status
created_at
updated_at

Use composite foreign keys to ensure that a workspace referenced by a tenant-scoped record actually belongs to the associated organization.

3.6 Mandatory tenant-isolation rules

Implement workspace isolation across:

PostgreSQL database queries.
PostgreSQL Row-Level Security.
Backend request context.
API authorization.
Redis cache keys.
Background jobs.
File and object storage.
Search indexing.
Notifications.
External integrations.
Analytics.
Reports and exports.
WebSocket connections, if implemented.
Audit logs.
Temporary files and generated documents.

Never rely only on frontend filtering for tenant isolation.

Request context

Every authenticated workspace operation must resolve and validate:

authenticated user
organization_id
workspace_id
membership
permissions
resource ownership

A recommended request pipeline:

Authentication → Tenant Context Resolution → Membership Validation → RBAC/ABAC Authorization → Resource Authorization → Request Validation → Rate Limiting → Business Logic → Database RLS → Audit Logging → Response.

Use a trusted server-side tenant context. Never trust an organization_id or workspace_id supplied by the frontend without validating membership and authorization.

Cross-workspace access

Cross-workspace access must be denied by default.

If platform support or administration requires exceptional access:

Require explicit authorization.
Restrict the target organization and workspace.
Use time-limited access.
Define the permitted actions.
Record the reason for access.
Maintain immutable audit records.
Revoke access when the approved period ends.

Organization-level membership must not automatically grant cross-workspace data access.

4. Authentication, RBAC and ABAC

Authorization must be permission-based and configurable.

Do not hardcode application behavior around fixed role names.

4.1 RBAC

Implement:

Role management.
Permission management.
Role-permission mapping.
User-role assignments.
Scope-based role assignments.
Resource-level permissions.

Example permission categories:

Create
View
View All
Update
Update All
Delete
Delete All
Approve
Export
Manage
Configure
4.2 ABAC

Attribute-based authorization must support conditions such as:

Organization.
Workspace.
Institution.
Department.
Subject.
Course.
Assigned class.
Resource ownership.
User attributes.
Record status.

Example:

A teacher may have permission to manage a particular subject without receiving permission to manage all subjects.

A teacher assistant may have access to view learning resources and evaluate assessments but may not have permission to modify the subject configuration.

4.3 Platform roles

Potential platform roles:

Platform Owner.
Platform Super Admin.
Customer Success Admin.
License Admin.
Integration Admin.
Security Admin.
Platform Auditor.
Support Operator.

These are examples, not hardcoded roles. The system must allow authorized administrators to create and configure roles.

4.4 Separation of identities and memberships

A user account is not the same as a workspace membership.

A user may have:

One global platform account.
An organization membership.
One or more workspace memberships.
Different roles in different workspaces.

Access must be evaluated using the active context and assigned permissions.

5. API Architecture and Versioning

API consistency is mandatory across the entire application.

5.1 API versioning

Use URI-based versioning.

Base API path:

/api/v1/

Examples:

/api/v1/platform/organizations
/api/v1/platform/workspaces
/api/v1/platform/institutions
/api/v1/platform/licenses
/api/v1/workspace/users
/api/v1/workspace/courses
/api/v1/workspace/assessments
/api/v1/workspace/reports

Future breaking API changes must be introduced through a new version, such as /api/v2/.

Do not make breaking changes silently to an existing version.

Non-breaking additions should preserve existing client compatibility.

Maintain API version documentation and a deprecation policy.

5.2 Mandatory API standards

Every API must implement the applicable requirements below:

Authentication.
Authorization.
Tenant context validation.
Request validation.
Pagination.
Filtering.
Sorting.
Standard response format.
Standard error format.
Request correlation ID.
Rate limiting.
Audit logging for sensitive operations.
Idempotency for critical operations.
OpenAPI documentation.

No module should introduce its own inconsistent API conventions.

5.3 Pagination

Use a consistent pagination convention.

Example:

GET /api/v1/platform/organizations?page=1&page_size=20

Response metadata should include:

page
page_size
total
total_pages

For large datasets, cursor-based pagination may be used where appropriate.

5.4 Filtering and sorting

Example:

GET /api/v1/platform/workspaces?status=ACTIVE&organization_id=123&sort_by=created_at&sort_order=desc

Validate allowed filters and sortable fields on the backend.

Never construct unsafe SQL using arbitrary client-supplied sorting or filtering fields.

5.5 Standard success response

Example:

json
{
  "success": true,
  "message": "Workspace created successfully",
  "data": {
    "id": "workspace_uuid",
    "name": "Engineering College"
  },
  "meta": {
    "request_id": "request_uuid"
  }
}
5.6 Standard error response

Example:

json
{
  "success": false,
  "message": "Workspace access denied",
  "error": {
    "code": "WORKSPACE_ACCESS_DENIED",
    "details": []
  },
  "meta": {
    "request_id": "request_uuid"
  }
}

Use appropriate HTTP status codes.

Do not expose stack traces, database internals, secret values, or sensitive information in API responses.

5.7 API security
Validate all input.
Enforce authorization server-side.
Prevent IDOR vulnerabilities.
Use rate limiting.
Protect against SQL injection.
Validate uploaded files.
Secure authentication and refresh-token handling.
Use idempotency keys for critical operations.
Maintain audit logs for sensitive actions.
Never return integration secrets in ordinary API responses.
6. Super Admin Portal

The Super Admin portal controls the complete AgnoHire LMS SaaS platform.

It is separate from organization and workspace administration.

The Super Admin must be able to manage customers, organizations, workspaces, subscriptions, licenses, product modules, platform users, integrations, security, and platform health.

6.1 Super Admin navigation modules

The proposed navigation contains 18 modules.

1. Dashboard

Platform-level overview:

Total organizations.
Total workspaces.
Active organizations.
Suspended organizations.
Active institutions.
Total licensed students.
Active student accounts.
Active faculty accounts.
Active modules.
Storage utilization.
Monthly active users.
API usage.
Assessment volume.
Coding execution volume.
Platform health.

Provide:

KPI cards.
Usage charts.
Customer growth charts.
License utilization.
Module adoption.
Platform service health.
Recent platform activity.
Alerts and incidents.

Do not mix platform-level SaaS metrics with individual students' academic performance.

2. Organization Management

Features:

Organization list.
Create organization.
Edit organization.
Organization details.
Activate/suspend organization.
Organization administrators.
Organization workspaces.
Subscription details.
License allocation.
Usage overview.
Configuration.
Integrations.
Audit history.

Organization detail tabs:

Overview.
Profile.
Workspaces.
Subscription.
License.
Users and Memberships.
Configuration.
Integrations.
Usage and Quotas.
Audit History.
3. Workspace Management

Features:

Workspace list.
Create workspace.
Edit workspace.
Workspace details.
Activate/suspend workspace.
Workspace administrators.
Workspace users and memberships.
Enabled modules.
License entitlements.
Workspace configuration.
Timezone and locale.
Domain configuration.
Storage.
Usage.
Integrations.
Audit history.

Workspace detail tabs:

Overview.
Profile.
Institution Details.
Workspace Administrators.
Users and Memberships.
License and Entitlements.
Enabled Modules.
Workspace Configuration.
Integrations.
Usage and Quotas.
Storage.
Audit History.
4. Institution Management

Features:

Institution list.
Institution creation.
Institution profile.
Institution type.
Accreditation details.
Campus management.
Department management.
Program management.
Academic year management.
Semester management.
Batch management.
Section management.
Academic configuration.

Keep institution management focused on educational structure, not SaaS subscriptions or workspace security.

5. Customer Management

Provide a business/CRM-oriented view of customers.

Important: Customer Management must not create a duplicate organization identity. It should operate as a customer relationship and support view over the canonical organization record.

6. Product and Module Management

Features:

Product catalog.
Module catalog.
Module dependencies.
Module availability.
Feature flags.
Module activation.
Module configuration.
Product-level capabilities.
7. License Management

Features:

License plans.
Create/edit license plans.
Assign licenses.
Renew licenses.
Suspend/reactivate licenses.
Custom enterprise licenses.
License validity.
Grace periods.
License utilization.

Potential quota dimensions:

Students.
Faculty.
Storage.
AI usage.
Coding execution.
Active modules.
8. Subscription and Billing Management

Features:

Subscription plans.
Customer subscriptions.
Billing status.
Invoices.
Payments.
Renewals.
Upgrades.
Downgrades.
Subscription suspension.
Payment history.

Support:

One organization subscription allocated across multiple workspaces.
Independent workspace subscriptions.
9. Usage and Quota Management

Track:

Student seats.
Faculty seats.
Storage.
AI usage.
Coding execution.
API requests.
Assessment attempts.
Video storage.
Video bandwidth.

Provide:

Usage history.
Quota alerts.
Threshold configuration.
Usage extensions.
Organization-level usage.
Workspace-level usage.
10. Platform User Management

Features:

Platform users.
User invitations.
Platform account status.
Session management.
Role assignment.
Account security.

Keep platform users separate from tenant users and workspace memberships.

11. Roles and Permissions Management

Features:

Role catalog.
Permission catalog.
Role creation.
Permission assignment.
RBAC configuration.
ABAC policy management.
Resource-level authorization.
Policy simulation.
Authorization history.
12. Tenant Configuration

Features:

Organization settings.
Workspace settings.
Custom domains.
Branding.
Regional settings.
Timezone.
Locale.
Authentication policies.
Security policies.

Configuration inheritance can follow:

Platform Defaults → Organization Configuration → Workspace Configuration.

This is configuration inheritance only. It must never imply inherited access rights or cross-workspace data visibility.

13. Integration Management

Manage global providers and customer-specific integrations.

Potential integrations:

SMTP.
AWS SES.
SendGrid.
SMS.
WhatsApp.
OAuth.
SAML.
OIDC.
LTI 1.3.
Moodle.
Kaltura.
H5P.
External storage.
AI providers.
Payment providers.
Custom REST APIs.

Distinguish:

Global integration provider configuration.
Organization-level connections.
Workspace-level connections.

Encrypt secrets at rest and never expose plaintext secrets through ordinary APIs.

14. Notification Management

Features:

Email templates.
SMS templates.
WhatsApp templates.
Notification channels.
Notification rules.
Delivery configuration.
Notification jobs.
Delivery logs.
Failure monitoring.
Retry handling.
15. Platform Analytics

Track:

Customer growth.
Workspace growth.
DAU, WAU, MAU.
Module adoption.
License utilization.
Storage consumption.
API usage.
Assessment volume.
Coding execution volume.

Only authorized platform administrators may access cross-workspace aggregate data.

Detailed tenant and student information must remain protected.

16. Audit and Security Management

Features:

Immutable audit events.
Login history.
Session history.
Permission changes.
Authorization policy history.
API access logs.
Security events.
Suspicious login activity.
Unauthorized workspace access attempts.
Privilege escalation alerts.
Data exports.
Cross-workspace support access history.
17. Support Management

Features:

Customer support tickets.
Incidents.
SLA tracking.
Customer history.
Support access requests.
Service history.

Support access must be explicitly approved, scoped, time-limited, and audited.

Prefer masked metadata-only access when full data access is unnecessary.

18. System Monitoring and Configuration

Features:

API health.
PostgreSQL health.
Redis health.
Worker health.
Storage health.
Application health.
Queue monitoring.
Latency.
Error monitoring.
Maintenance mode.
Global security settings.
Session policies.
Password and MFA policies.
Rate limits.
Data retention.
Backup configuration.
7. License and Entitlement Architecture

Keep the following entities separate:

Product → License Plan → Customer Subscription → Tenant Entitlements.

Product

Represents the AgnoHire LMS product.

License Plan

Defines commercial capabilities and limits:

Student quota.
Faculty quota.
Storage quota.
AI quota.
Coding execution quota.
Enabled modules.
Validity.
Grace period.
Customer Subscription

Represents the commercial relationship and billing arrangement.

Tenant Entitlements

Defines the actual capabilities granted to an organization or workspace.

Support organization-level subscriptions and workspace-level subscriptions.

Potential license statuses:

Trial.
Active.
Grace Period.
Expired.
Suspended.
Renewal Pending.
Custom Enterprise.

A user account is not equivalent to a license entitlement.

A student may have an account but no active student entitlement.

All license and entitlement checks must be enforced on the backend.

8. Native LMS Architecture

The native LMS must remain fully functional without external platforms.

Proposed core modules:

Course Management.
Subject Management.
Topic Management.
Lesson and Learning Unit Management.
Learning Content Management.
Video Management.
Document and PDF Management.
Assessment Management.
Question Bank.
Assignment Management.
Student Learning Portal.
Teacher Portal.
Academic Administration.
Coding Practice.
Communication Development.
Interview Preparation.
Progress Tracking.
Reports and Analytics.
Certificates.
Notifications.
Learning Path Management.
8.1 Course structure

A flexible learning structure:

Course → Subject → Topic → Lesson/Learning Unit.

Example:

Course: Java Programming

Subject: Core Java

Topic: Object-Oriented Programming

Lessons:

1.1 Introduction to OOP.
1.2 Classes and Objects.
1.3 Inheritance.
1.4 Polymorphism.

Teachers should be able to attach:

Recorded videos.
Uploaded videos.
PDFs.
Documents.
External URLs.
Interactive content.
Presentations.
Assessments.
Assignments.

Provide flexible ordering and publication controls.

9. Assessment Management

Assessment Management is a major LMS capability.

Teachers should be able to create assessments using:

Manually created questions.
Existing question banks.
Uploaded PDFs or documents containing questions.
Imported question files.
Reusable questions.
AI-assisted question generation, where enabled.

Supported assessment/question types should include:

Multiple Choice Questions.
Multiple Select Questions.
True/False.
Short Answer.
Long Answer.
Essay.
Fill in the Blank.
Matching.
Ordering/Sequencing.
Numerical Answer.
Descriptive Answer.
Coding Questions.
Audio/Video Response.
File Upload.
Quiz.
Practical Assessment.
Assessment configuration
Assessment title and description.
Instructions.
Course/subject/topic association.
Question selection.
Question-bank selection.
Marks and weightage.
Negative marking.
Pass percentage.
Duration.
Start/end date.
Attempt limits.
Randomized questions.
Randomized options.
Section-based assessments.
Question navigation.
Auto-save.
Submission rules.
Retake rules.
Result visibility.
Certificate or completion rules.
Evaluation

Support both automatic and manual evaluation.

Automatic evaluation:

MCQ.
Multiple select.
True/False.
Matching.
Ordering.
Fill in the blank.
Numerical answers.
Coding test cases.
Configured objective-answer matching.

Manual evaluation:

Essay.
Descriptive answers.
File uploads.
Practical submissions.
Subjective responses.
Audio/video responses where teacher review is required.

Provide hybrid evaluation where automatically evaluated answers and manually evaluated answers contribute to the same assessment result.

PDF question extraction

When teachers upload a PDF:

Extract text using suitable document-processing technology.
Detect question boundaries.
Detect question types.
Extract answer options.
Identify answer keys where present.
Extract explanations if available.
Preserve source references.
Allow teacher review and correction.
Save approved questions into the question bank or assessment.

Never publish extracted questions automatically without teacher review.

Teacher evaluation workflow

Teacher should be able to:

View submissions.
Review individual answers.
Assign marks.
Add feedback.
Use rubrics.
Add internal comments.
Return for correction if permitted.
Publish results.
Student experience

Students should be able to:

View available assessments.
Read instructions.
Attempt questions.
Save progress.
Navigate questions.
Submit answers.
View results when permitted.
Review feedback.
Understand areas needing improvement.
10. Coding Practice and Communication Development

The platform should support student skill development beyond conventional academic courses.

10.1 Coding practice

Provide a coding-practice environment with:

Predefined coding question bank.
Programming language selection.
Code editor.
Sample test cases.
Hidden test cases.
Code execution.
Automatic evaluation.
Submission history.
Execution results.
Difficulty levels.
Topic-based practice.
Student coding progress.
Teacher-assigned coding assessments.

Support secure code execution using isolated execution infrastructure.

Do not execute arbitrary student code directly inside the main application backend.

10.2 Communication development

Provide tools for:

English communication practice.
Grammar exercises.
Vocabulary building.
Reading comprehension.
Listening practice.
Speaking practice.
Pronunciation practice.
Presentation skills.
Group discussion practice.
Interview communication.
Confidence development.

Provide progress reports and teacher feedback.

10.3 Interview preparation

Provide:

Technical interview questions.
HR interview questions.
Aptitude practice.
Communication assessments.
Mock interviews.
Interview feedback.
Improvement recommendations.
11. External Integration Architecture

External platforms must be optional and independently configurable.

The native LMS must continue working when no integration is enabled.

Potential integrations:

Platform	Purpose	Integration Direction
Moodle / Iomad	External LMS	LMS interoperability
Kaltura Community Edition	Video management	Video content
H5P	Interactive learning content	Content interoperability
OpenStax	Open educational resources	Content/resource access
LTI 1.3 providers	External learning tools	Launch and grade exchange
External coding engines	Coding execution	Programming assessment
AI providers	AI-based assistance	Optional AI services
11.1 LTI 1.3 and LTI Advantage

Support external tools through LTI 1.3 and applicable LTI Advantage services.

Potential capabilities:

Secure tool launch.
Deep Linking.
Assignment and Grade Services.
Names and Role Provisioning Services.

Support the reverse integration direction where appropriate, allowing another LMS to launch AgnoHire learning resources.

11.2 Moodle / Iomad

Explore two deployment/integration configurations:

One Iomad company per organization.
One Iomad company per workspace.

The architecture should support both options.

Do not assume that installing one external LMS automatically provides AgnoHire's workspace isolation. Validate tenant mapping, authorization, data ownership, and integration credentials.

11.3 Kaltura Community Edition

Investigate:

Video recording.
Video uploading.
Video editing.
Subject-wise channels.
Playlists.
Interactive video quizzes.
Video analytics.

Kaltura integration must respect organization/workspace isolation.

11.4 H5P

Investigate:

Interactive presentations.
Interactive quizzes.
Branching scenarios.
Drag-and-drop questions.
Interactive videos.
Question-based presentations.
Learning-content embedding.
11.5 Integration isolation

Every integration connection must have an explicit scope:

Platform.
Organization.
Workspace.

Store integration configuration and secrets securely.

Prevent one workspace from using another workspace's connection unless explicitly authorized.

12. UI/UX Standards and Colour Palette

The entire application should follow a clean, modern, enterprise-grade design.

Use React, shadcn/ui, and Tailwind CSS.

12.1 Arctic Theme — Default Palette
Purpose	Colour
Primary / Brand Blue	
#3B6CF6
Background	
#F7F9FC
Card / Surface	
#FFFFFF
Borders	
#E2E8F0
Primary Text	
#0F172A
Secondary Text	
#475569
Success	
#16A34A
Warning	
#D97706
Danger	
#DC2626
Information	
#2563EB
UI design expectations
Clean enterprise dashboard.
Consistent sidebar navigation.
Clear page hierarchy.
Consistent typography.
Consistent spacing.
Responsive layouts.
Accessible controls.
Reusable components.
Meaningful empty states.
Loading indicators.
Error states.
Confirmation dialogs.
Inline form validation.
Searchable tables.
Pagination.
Filters.
Sorting.
Status indicators.
Form design rules

Do not use wizards for ordinary forms.

Use conventional forms with:

Logical sections.
Inline validation.
Two-column layouts where appropriate.
Clear field labels.
Helpful descriptions.
Required-field indicators.
Confirmation dialogs for destructive actions.

Do not introduce step-based forms simply because a form contains multiple fields.

Complex provisioning may justify a guided process only if separately approved.

Dashboard design

Use:

KPI cards.
Data tables.
Charts.
Filters.
Activity feeds.
Status indicators.
Contextual actions.

Avoid unnecessary visual complexity.

Maintain the same design language across Super Admin, organization, workspace, teacher, and student portals.

13. Database and Data Architecture Standards

Use PostgreSQL as the main database.

Requirements:

UUID-based primary keys where appropriate.
Explicit foreign keys.
Composite foreign keys for tenant relationships.
Appropriate indexes.
Unique constraints.
Check constraints.
Transaction management.
Soft deletion where justified.
Immutable audit records.
Database migrations.
RLS policies.
Database rules
Do not store tenant-owned data without the appropriate tenant context.
Never rely only on application-level filtering.
Use RLS for tenant-scoped tables.
Ensure foreign keys cannot connect records across unauthorized tenant boundaries.
Index organization_id and workspace_id appropriately.
Keep platform-wide records separate from tenant-scoped records.
Maintain data consistency during organization/workspace provisioning.
Avoid unnecessary duplication of canonical entities.
Use migrations for every schema change.
Test RLS using different workspace identities.
Provisioning reliability

Organization/workspace provisioning must be transactional or safely retryable.

Never leave a partially provisioned tenant in an unusable state.

Implement:

Provisioning status.
Idempotency.
Retry handling.
Rollback or compensating actions.
Failure logging.
Recovery procedures.
14. Redis, File Storage and Background Jobs
Redis

Use tenant-aware cache keys.

Example:

org:{organization_id}:workspace:{workspace_id}:courses:{course_id}

Never create cache keys that allow one workspace to retrieve another workspace's cached data.

File storage

Use tenant-aware object storage paths.

Example:

organizations/{organization_id}/workspaces/{workspace_id}/courses/{course_id}/resources/{file_id}

Validate ownership and permissions for:

Upload.
Download.
Preview.
Delete.
Sharing.
Temporary access URLs.
Background jobs

Every tenant-specific job must carry and validate:

organization_id.
workspace_id.
initiating user or system identity.
operation scope.

Never run a tenant job without validating its tenant context.

15. Audit Logging and Security

Audit important operations, including:

Login and logout.
Failed authentication.
Organization creation and suspension.
Workspace creation and suspension.
Role and permission changes.
License assignment.
Subscription changes.
Integration configuration.
File exports.
Sensitive data access.
Cross-workspace support access.
Administrative configuration changes.

Recommended audit attributes:

Event ID.
Actor ID.
Organization ID.
Workspace ID.
Action.
Resource type.
Resource ID.
Timestamp.
IP address, where appropriate.
Request ID.
Before/after values where safe.
Reason or justification for sensitive operations.

Audit records must be protected from unauthorized modification.

16. Backend Project Structure

A modular structure is recommended.

Example:

backend/
- app/
  - main.py
  - core/
    - config.py
    - security.py
    - exceptions.py
    - logging.py
    - middleware.py
  - database/
    - session.py
    - base.py
    - migrations/
  - tenancy/
    - context.py
    - middleware.py
    - dependencies.py
    - policies.py
  - authorization/
    - rbac.py
    - abac.py
    - permissions.py
    - resource_access.py
  - modules/
    - organizations/
    - workspaces/
    - institutions/
    - customers/
    - products/
    - licenses/
    - subscriptions/
    - users/
    - roles/
    - integrations/
    - notifications/
    - courses/
    - subjects/
    - lessons/
    - assessments/
    - question_bank/
    - coding/
    - communication/
    - analytics/
    - audit/
    - support/
  - services/
  - repositories/
  - schemas/
  - api/
    - v1/
  - workers/
  - tests/

This is a proposed organization, not a requirement to create every folder immediately.

Maintain clear boundaries between modules.

17. Frontend Project Structure

Recommended structure:

frontend/
- src/
  - app/
  - components/
    - ui/
    - layout/
    - shared/
  - modules/
    - dashboard/
    - organizations/
    - workspaces/
    - institutions/
    - customers/
    - products/
    - licenses/
    - subscriptions/
    - users/
    - roles-permissions/
    - integrations/
    - notifications/
    - analytics/
    - audit-security/
    - support/
    - courses/
    - subjects/
    - assessments/
    - question-bank/
    - coding/
    - communication/
  - hooks/
  - services/
  - api/
  - contexts/
  - layouts/
  - routes/
  - lib/
  - types/
  - styles/

Use reusable components rather than duplicating UI across modules.

Keep API communication separate from presentation components.

Enforce permission-based visibility in the UI, but never treat frontend visibility as a replacement for backend authorization.

18. Testing Requirements

Testing is mandatory, especially for multi-tenant security.

Unit tests

Test:

Business logic.
Validation.
Authorization rules.
Entitlement checks.
Assessment evaluation.
Tenant-context resolution.
Integration tests

Test:

APIs.
Database operations.
RLS policies.
Redis.
File storage.
Background jobs.
External integration behavior.
Multi-tenant isolation tests

Create at least:

Organization A / Workspace A1.
Organization A / Workspace A2.
Organization B / Workspace B1.

Verify:

A1 cannot access A2 data.
A2 cannot access A1 data.
A1 cannot access B1 data.
B1 cannot access A1 or A2 data.
Organization membership alone does not grant cross-workspace access.
Direct API requests cannot bypass tenant isolation.
Cache keys cannot leak data.
Files cannot be accessed across workspaces.
Background jobs cannot execute against unauthorized workspaces.

Test both permitted and denied scenarios.

API tests

Every API must be tested for:

Authentication.
Authorization.
Tenant validation.
Input validation.
Pagination.
Filtering.
Sorting.
Error handling.
Idempotency where required.
19. Development Priority

Implement in a controlled order.

P0 — Core security foundation
Database foundation.
Organization model.
Workspace model.
Tenant context.
PostgreSQL RLS.
Authentication.
RBAC and ABAC foundation.
API versioning.
Audit foundation.
P1 — Platform foundation
Frontend application shell.
Super Admin navigation.
Dashboard.
Platform user management.
Roles and permissions.
P2 — Tenant administration
Organization Management.
Workspace Management.
Institution Management.
Customer Management.
P3 — Commercial administration
Product and Module Management.
License Management.
Subscription and Billing.
Usage and Quotas.
P4 — Platform configuration
Tenant Configuration.
Integration Management.
Notification Management.
P5 — Governance and operations
Platform Analytics.
Audit and Security.
Support Management.
P6 — Infrastructure operations
System Monitoring.
Global Configuration.
Backup and retention.
Operational alerts.
P7 — Native LMS
Courses.
Subjects.
Topics.
Lessons.
Learning resources.
Teacher portal.
Student portal.
Assessment Management.
Question Bank.
Coding Practice.
Communication Development.
Reports and Analytics.
P8 — External integrations
LTI 1.3.
Moodle/Iomad.
Kaltura.
H5P.
OpenStax.
Other approved providers.

Do not compromise the multi-tenant foundation to accelerate feature development.

20. Mandatory Development Instructions for Claude

You must follow these instructions throughout this project.

Architecture
Understand the existing codebase before proposing modifications.
Follow the defined organization → workspace → institution architecture.
Treat workspace as the primary security boundary.
Do not weaken tenant isolation for convenience.
Use modular architecture.
Avoid unnecessary microservices.
Do not duplicate canonical organization, workspace, or institution entities.
Keep platform administration separate from tenant administration.
Code quality
Write maintainable, reusable, production-oriented code.
Follow consistent naming conventions.
Use type hints in Python.
Use appropriate validation schemas.
Keep business logic separate from API controllers.
Keep database access organized.
Handle exceptions consistently.
Avoid hardcoded configuration.
Avoid unnecessary dependencies.
Add tests for new features.
API standards
Every API must follow /api/v1/.
Every tenant API must validate tenant context.
Every API must enforce server-side authorization.
Follow consistent pagination, filtering, and sorting.
Use standard response and error formats.
Maintain OpenAPI documentation.
Add request correlation IDs.
Apply rate limiting.
Add audit logging where required.
UI/UX standards
Use React, shadcn/ui, and Tailwind CSS.
Follow the Arctic Theme colour palette.
Use consistent layouts and reusable components.
Do not introduce wizard-based ordinary forms.
Provide loading, empty, error, and success states.
Ensure responsive layouts.
Use accessible controls.
Do not hardcode permissions in UI components.
Security
Enforce PostgreSQL RLS.
Validate composite tenant relationships.
Protect file and cache isolation.
Secure background jobs.
Encrypt integration credentials.
Prevent IDOR and cross-tenant access.
Maintain audit logs.
Test tenant isolation continuously.
Collaboration and execution workflow

Do not automatically modify the codebase before presenting the implementation plan when a task involves significant changes.

For each major feature or architectural change:

Inspect the relevant existing code.
Identify existing functionality.
Identify missing functionality.
Explain the proposed architecture.
Identify affected frontend modules.
Identify affected backend modules.
Identify database changes.
Identify API changes.
Identify security and tenant-isolation implications.
Identify test requirements.
Present the implementation plan.
Wait for approval before making significant code modifications.

For small, explicitly authorized fixes, proceed directly when the requested scope is clear.

Do not claim that a feature is implemented without inspecting and verifying the actual code.

Do not assume that a proposed architecture already exists in the repository.

21. Important Architectural Decisions Still Requiring Confirmation

Do not silently make these decisions. Present options and explain trade-offs when implementation reaches them.

Final Python backend framework: FastAPI or another Python framework.
Authentication implementation and token/session strategy.
Background job technology.
Object storage provider.
Code execution infrastructure.
Search engine, if required.
WebSocket and real-time communication architecture.
Payment gateway.
AI provider and AI usage metering.
Detailed deployment and infrastructure architecture.
Subscription billing model and commercial rules.
Final institution-to-workspace cardinality and operational constraints.

The technology choices already stated as required must not be changed without approval.

22. Initial Instructions to Claude

You are acting as the senior software architect and development assistant for AgnoHire LMS.

First, understand this entire document and use it as the project's foundational architectural context.

Do not immediately start implementing every module.

Begin by:

Summarizing your understanding of the product.
Confirming the organization, workspace, and institution relationship.
Explaining the workspace-level isolation strategy.
Reviewing the proposed technology stack.
Reviewing the Super Admin module architecture.
Identifying architectural gaps, risks, and conflicting requirements.
Identifying decisions that need confirmation.
Proposing a phased technical implementation roadmap.

When inspecting an existing repository, distinguish clearly between:

Already implemented features.
Partially implemented features.
Missing features.
Existing implementation problems.
Proposed improvements.

Treat this document as the baseline project specification. If a future requirement conflicts with a mandatory security or architecture rule, identify the conflict before proposing a solution.

The highest priority is a secure, scalable, maintainable, workspace-isolated LMS with a complete native learning experience and optional external integrations.