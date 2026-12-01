# IOMAD Complete Module, Feature and Capability Investigation

**STATUS: CHECKPOINT 1 of 3 (IOMAD-native components, version verification, classification). Checkpoints 2 (Moodle core) and 3 (admin/platform, coverage review, final master table) are NOT done. This document is NOT complete and must not be read as a full inventory.**

Date: 2026-11-19. Research-only; nothing in LMS-AH, IOMAD source, any database or any plugin set was changed. Supporting data and scripts: `spikes/phase0/research/` (`components.json`, `checkpoint1_tables.md`, `checkpoint1_rolematrix.md`, three Python scripts).

Evidence tags used: **[SRC]** read from source files (path given), **[DOC]** from an official documentation page (URL given), **[PROVEN]** demonstrated by running something in the Phase 0 spike (limited, 5.1.9 tree), **[NOT VERIFIED]** could not be confirmed.

---

## 1. Executive summary (Checkpoint 1 only)

- Target release **IOMAD 5.2.5** (branch `IOMAD_502_STABLE`, maturity STABLE, Moodle 5.2 base) [SRC `public/version.php`]. GitHub's default branch is still `IOMAD_501_STABLE` (5.1.9). The docs Releases page does not list 5.2 at all [DOC https://docs.iomad.org/wiki/Releases], so 5.2 documentation coverage is weaker than for 5.1.
- Compared against a Moodle `MOODLE_502_STABLE` reference tree, IOMAD 5.2.5 contains **368 plugin components**: **42 IOMAD-only (Category A)**, **48 Moodle-core components that IOMAD modified**, **278 core components identical** to Moodle. No Moodle component is missing from IOMAD [SRC, `research/components.json`].
- IOMAD-only components declare **187 capabilities**, using **7 IOMAD-specific role archetypes** (client administrator, client report only, company manager, company department manager, company report only, company course editing teacher, company course non-editing teacher) plus Moodle's own archetypes. A new capability context, `CONTEXT_COMPANY`, is used by most of them [SRC `block_iomad_company_admin/db/access.php`, `local_iomad/db/install.php`].
- The IOMAD-native functional surface is: multi-tenant **companies** with parent/child hierarchy, **departments** with department managers, company-level **capability restrictions** and role templates, per-company **branding/themes**, **licences** and licence enrolment, **course sharing** between companies, **training events** with locations/approval/waiting lists, **learning paths**, **microlearning threads**, **competency framework/template sharing per company**, an **e-commerce shop**, IOMAD **certificates**, **custom pages**, a **per-company policy tool**, **account merge**, **OIDC/SAML2 login**, and **10 company-aware reports**.
- 48 core components are IOMAD-modified; 25 of the 48 differ only in `db/access.php` (company role archetypes added to core capabilities). Notable heavier changes: `tool_mfa` (37 files), `tool_lp` (7), `mod_bigbluebuttonbn` (3), `auth_email`.
- Between 5.1.9 and 5.2.5: **added** `aiprovider_awsbedrock`, `aiprovider_gemini`; **removed** `block_activity_modules`, `qtype_random`, `tool_moodlenet` (these are Moodle upstream changes seen through IOMAD) [SRC].
- **Limits of this checkpoint:** docs for licences, courses, users and competencies category pages returned 404 or "under construction"; behaviour of those areas is described from source structure only and marked NOT VERIFIED where relevant. No running 5.2.5 instance exists (the Phase 0 spike runs 5.1.9).

---

## 2. Methodology and version

| Item | Finding | Evidence |
|---|---|---|
| Target IOMAD | 5.2.5 (Build 20261112), STABLE | `iomad502/public/version.php` |
| Moodle base | 5.2 (`$version 2026042005.00`) | same |
| Reference Moodle tree | `MOODLE_502_STABLE` (`2026042005.01`) | `moodle502/public/version.php` |
| Prior tree (version differences only) | IOMAD 5.1.9 (`IOMAD_501_STABLE`) | `iomad/public/version.php` |
| Other IOMAD branches | 401..405, 500, 501, 502 | `git ls-remote` |
| Docs release table | 5.1 initial Mar 2026, support ends Apr 2027; 5.2 not listed | https://docs.iomad.org/wiki/Releases |

**Method.** (1) Component lists were built from each tree's `lib/components.json` plus plugin sub-plugin declarations, then diffed (SHA-1 of whitespace-normalised files, excluding tests, JS build output, images). (2) For every non-identical component: `version.php`, `db/access.php` (capabilities, context level, archetype defaults), `db/services.php`, `db/tasks.php`, `db/install.xml`, `thirdpartylibs.xml` and the plugin name from `lang/en` were extracted by script. (3) Documentation pages were fetched from docs.iomad.org and iomad.org. (4) Role names and creation were read from `local_iomad/db/install.php` and block language strings.

**Caveat on "modified core":** the reference tree is Moodle's `MOODLE_502_STABLE` HEAD, whose build number (`...05.01`) is one step ahead of IOMAD's (`...05.00`). A few differences may therefore be Moodle point-release drift, not IOMAD changes. Most differences are clearly IOMAD (company archetypes in `db/access.php`).

**Source repository:** https://github.com/iomad/iomad (GPL-3.0 per `COPYING.txt`).

---

## 3. IOMAD architecture overview [SRC + DOC]

- IOMAD is a Moodle distribution that adds multi-tenancy ("companies") by adding `local_iomad` (core data model and 15 scheduled tasks), `block_iomad_company_admin` (the IOMAD dashboard: pages such as `company_departments.php`, `company_managers_form.php`, `company_license_list.php`, `uploaduser.php`, `user_bulk_download.php`, `company_capabilities.php`, `editcompanies.php`), a custom capability context `CONTEXT_COMPANY`, company-aware roles, and company filtering inside many core pages.
- Companies are "logically separate" sets of data; users with the right capability can switch between them, and a user can be manager in one company and ordinary user in another [DOC https://www.iomad.org/multi-tenancy/]. Isolation is application-level (shared Moodle database, `company_id` linkage), not database-level [SRC tables `local_iomad_companies`, `local_iomad_company_users` ...; the isolation property itself is NOT VERIFIED by test].
- Courses can be dedicated to one company, shared with selected companies, or shared with all [DOC multi-tenancy]; tables `local_iomad_company_courses`, `local_iomad_company_shared_courses`, `local_iomad_company_created_courses` [SRC].
- Per-company web hostname routing ("Webserver hostname") sends visitors of a hostname to a company; from IOMAD 5.1 the web root is `/public` [DOC https://docs.iomad.org/wiki/Configuring_advanced_company_options].
- IOMAD exposes its own web-service functions (about 36 in the company admin block, plus learning path, microlearning, commerce, licence, certificate and policy functions) [SRC `db/services.php`]. A subset was proven callable in the Phase 0 spike on 5.1.9 (company/user/course/enrolment creation, grade read), including the quirk that `create_companies` creates the company but returns an error.

---

## 4. IOMAD-specific module inventory (Category A): 42 components

(Generated table with release, maturity, capability, service, task and table counts is in Appendix A below. Summary by family:)

| Family | Components |
|---|---|
| Core/admin | `local_iomad`, `block_iomad_company_admin`, `block_iomad_company_selector`, `local_iomadcustompage`, `local_iomad_oidc_sync` |
| Dashboard/user blocks | `block_iomad_html`, `block_iomad_link`, `block_iomad_mycourses`, `block_iomad_onlineusers`, `block_iomad_reports`, `block_iomad_welcome` |
| Learning | `block_iomad_learningpath`, `block_iomad_microlearning`, `mod_trainingevent`, `block_iomad_approve_access`, `mod_iomadcertificate`, `enrol_license` |
| Commerce | `block_iomad_commerce` |
| Availability | `availability_company`, `availability_trainingevent`, `availability_iomadcoursecompletion` |
| Authentication | `auth_iomadoidc`, `auth_iomadsaml2` |
| Reports | `local_report_attendance`, `_companies`, `_completion`, `_completion_monthly`, `_completion_overview`, `_emails`, `_license_usage`, `_user_license_allocations`, `_user_logins`, `_users` |
| Admin tools | `tool_iomadmerge`, `tool_iomadpolicy`, `tool_redocerts`, `tool_checklearningrecords`, `tool_iomadsite` |
| Filter / themes | `filter_iomad`, `theme_iomad`, `theme_iomadboost`, `theme_iomadbootstrap` |

Note: the Phase 0 plan listed fewer IOMAD-only components because the 5.1.9 directory listing used name patterns; the Moodle diff also found `availability_company`, `availability_trainingevent`, `enrol_license`, `tool_redocerts`, `tool_checklearningrecords` and the report plugins as IOMAD-only.

## 5. Moodle core inventory

Checkpoint 2. This checkpoint only classifies: **278 core components unchanged**, **48 modified** (Appendix B).

---

## 6. Module-by-module analysis (Checkpoint 1 modules)

Role abbreviations: ClientAdm = client administrator, CoMgr = company manager, DeptMgr = company department manager, CoRpt/ClientRpt = report-only roles, CoEdTch/CoNonEdTch = company course (non-)editing teacher. Capability-to-role defaults quoted below are SHIPPED defaults from `db/access.php`; sites and companies can change them (Restrict capabilities). Full matrix: Appendix C.

### 6.1 Company / institution management (Category A) - `local_iomad`, `block_iomad_company_admin`
**Purpose.** Create and run tenants.
**Features** [DOC dashboard map, advanced settings page, manage companies page; SRC capabilities]:
- Create company, edit company, **advanced company settings**, manage companies (list, indented child companies, "show suspended companies"), import companies, optional profiles (custom company fields), restrict capabilities, email templates, custom pages.
- Advanced settings: company email-domain list (auto-assign self-registered users), maximum active users, webserver hostname, apply role template, available role templates for children, parent company, shop access and payment account, **contract end date** (suspends company and all its users on that date, reporting data kept), **terminate after** (clears licences, enrolments and interactions after suspension), custom company fields, manager digest emails (completion/reminder/both, chosen weekday, template set), user defaults, appearance (theme, colours, CSS, custom menus), certificate design overrides [DOC https://docs.iomad.org/wiki/Configuring_advanced_company_options].
- Manage companies actions: overview report, manage company, create child company, suspend company (hides it and suspends all users), delete company (removes users, departments, licences, reporting data, and company-only courses; requires confirming a backup checklist; irreversible) [DOC https://docs.iomad.org/wiki/Manage_companies].
- Scheduled tasks: suspend and terminate companies, sync departments and institutions (`sync_departments_task`, `sync_institutions_task`), manager digests [SRC `local_iomad/db/tasks.php`].
**Role access (default).** Company-level view tabs (company, user, course, licence management) are allowed to ClientAdm, CoMgr, DeptMgr; competency management view to ClientAdm and CoMgr; adding a company is ClientAdm only (`block/iomad_company_admin:company_add`, write, `CONTEXT_COMPANY`) [SRC].
**Workflow (create tenant).** Dashboard > Company > Create company (name, shortname, city, country, optional parent) > configure advanced settings > add departments > assign managers > assign courses/licences [DOC + SRC; UI flow NOT VERIFIED in a running 5.2.5 instance].
**Inputs/outputs.** Company profile, domains, hostname, policies, theme; outputs company records, overview report, scheduled emails.
**Benefits.** Central governance of many institutions in one install; automatic suspension at contract end; per-tenant branding and hostname.
**Use case.** A university group with several colleges as separate companies under a parent.
**Limitations.** Logical isolation only; deleting a company is irreversible; parent/child visibility rules not fully documented [DOC].
**Availability.** Native. Licence GPL-3.0.

### 6.2 Company hierarchy (parent/child) and resellers (Category A)
- Parent and child companies model groups, hidden sub-areas and resellers; setup by choosing a parent in advanced settings or "Create child company" [DOC https://docs.iomad.org/wiki/How_to_use_parent_and_child_companies].
- Parent managers automatically become managers of child companies; licences can be split between parent and child (child limited by slots given to the parent; child licence inherits type and dates; courses chosen from those on the main licence) [DOC].
- Reseller pattern requires a **custom site role** with four capabilities (add child company, split licence to child, edit company licences, suspend company) [DOC].
- Limitations: visibility of users, reports and courses between parent and child "not fully explained" in docs [NOT VERIFIED].

### 6.3 Departments and managers (Category A)
- Tree of departments with long name and shortname; create, edit, delete, import (`company_department_import_form.php` [SRC]); users may belong to several departments [DOC https://docs.iomad.org/wiki/Departments_and_how_to_use_them].
- Roles per department: user, **department manager** (manage and report on users in department and sub-departments), **report only**. Company managers can only be assigned at the top level [DOC].
- Scope: department pickers and reports show only the user's department subtree. Users removed from all departments fall back to the top-level company department [DOC].
- Not covered in docs: course assignment by department (the docs page says so) although source has `departmentid` parameters in `assign_courses`/`assign_users` [SRC `externallib.php`].
- Benefit: per-faculty/per-college management inside a college tenant. Limitation: top-level-only company managers.

### 6.4 Roles, permissions and capability restriction (Category A)
- 7 IOMAD role archetypes created at install (client administrator, client report only, company manager, company department manager, company report only, company course editing teacher, company course non-editing teacher) [SRC `local_iomad/db/install.php`, block lang strings].
- **Restrict capabilities:** per company, switch individual capabilities off for a role without touching the site role; save the set as a **role template** and apply it to other companies; templates are copied (editing a template does not change companies that already used it) [DOC https://docs.iomad.org/wiki/Restrict_capabilities]; tables `local_iomad_company_role_restrictions`, `_role_templates`, `_role_templates_caps`, `_role_templates_ass` [SRC].
- IOMAD also changes the capability defaults of 25 core components (files differ only in `db/access.php`), e.g. `mod_quiz`, `mod_assign` (diff of `db/access.php`, e.g. company course editor/non-editor added) [SRC].
- Benefit: tenant-specific permission sets without custom code. Limitation: restrictions can only remove capabilities held at site level.

### 6.5 User and people management (Category A, plus core Moodle)
- Dashboard Users tab: create user, edit users (department edit pencil, role dropdown), department users and managers, assign to company, **upload users** (`uploaduser.php`), **user bulk download** (`user_bulk_download.php`), approve training events, **merge accounts** [DOC dashboard map; SRC page scripts].
- `tool_iomadmerge`: merges user accounts (tool; table `tool_iomadmerge`, no capabilities declared in `access.php`) [SRC]. Merge details NOT VERIFIED.
- Self-registration with company email-domain auto-assignment [DOC advanced settings]; webservice `block_iomad_company_admin_sync_users` for bulk sync [SRC].
- Users docs page returned 404; details of upload columns and bulk download formats NOT VERIFIED.

### 6.6 Course management, sharing, groups and locations (Category A over Moodle core)
- Dashboard Courses tab: create course, user enrolments, **IOMAD course settings** (per-course options such as validity/expiry in `local_iomad_courses`/`company_course_options` [SRC tables]), assign to company, **company groups**, **assign course groups**, **teaching locations**, **recreate stored certificates**, **learning paths**, **import completion records** [DOC dashboard map].
- Sharing modes: dedicated, shared with selected companies, shared with all [DOC multi-tenancy].
- Course completion archive: reports read a separate store of completions, kept after a course is cleared and retaken [DOC https://docs.iomad.org/wiki/How_to_use_completion_reports].
- Training validity ("training valid length") and expiry warnings via tasks `course_expiry_warning_task`, `course_not_started_task`, `course_not_completed_task` [SRC `local_iomad/db/tasks.php`; DOC completion reports].
- Courses docs page 404: remaining detail NOT VERIFIED.

### 6.7 Licences (Category A) - `enrol_license`, `local_iomad`
- Licence tables: `local_iomad_company_licenses`, `_license_users`, `_license_courses` [SRC]. Enrolment plugin `enrol_license` (services `enrol_license_enrol_user`, `get_instance_info`; cron task) [SRC].
- Dashboard: licence management; user licence allocations; allocate/unallocate; revoke unused; `expire_licenses_task`, `company_license_expiring_task` [SRC]. Licence reports: allocations graph (select licence and period) and per-user allocations (filter by licence/course/department; counts for reusable licences) [DOC https://docs.iomad.org/wiki/Other_IOMAD_reports].
- Child-company licence splitting (see 6.2). Web-service: allocate/create/edit/delete licences [SRC].
- Licence-type definitions (subscription/programme/reusable names) in docs: page "under construction" [DOC https://docs.iomad.org/wiki/Licenses_and_how_to_use_them]; types in source NOT VERIFIED beyond "reusable" mention in reports docs.

### 6.8 Training events and teaching locations (Category A) - `mod_trainingevent`, `block_iomad_approve_access`
Documented in detail [DOC https://docs.iomad.org/wiki/Training_events_and_teaching_locations]:
- Activity for face-to-face sessions: name, dates/times, teaching location, **approval type** (none; department manager; company manager; manager then company manager; manually added), waiting list, capacity override, notification to course teachers, reminders, lock date, exclusive sign-up.
- Locations (name, address, capacity, virtual flag) are managed at Dashboard > Courses > Teaching locations; clash checks per location.
- Workflow: student "Mark as attending" or manager books users; attendee actions: remove, move to another event, grade/mark attended; waiting list auto-promotion; approvals via Users > Approve training events with emails.
- Capabilities (default): `block/iomad_approve_access:approve` ClientAdm, CoMgr, DeptMgr [SRC]; 8 capabilities in `mod_trainingevent`.
- Docs do not fully define which roles manage attendees inside the activity [DOC]; check Appendix C.
- Attendance report lists attendees per course event; downloadable checklist [DOC other reports].
- Task `send_reminder_emails`, `trainingevent_not_selected_task` [SRC].

### 6.9 Learning paths (Category A) - `block_iomad_learningpath`
- Source: services to create/activate/copy/delete paths, add/remove/order courses, add/remove users and groups [SRC `db/services.php`]; tables `learningpath`, `_courses`, `_groups`, `_users`, `_competency_templates`; task `sync_plans_from_template_learningpaths_task` links paths to Moodle learning-plan templates [SRC]. IOMAD also modifies `tool_lp` templates pages for learning paths (diff of `form/template_learningpaths.php` etc.) [SRC].
- Products can include learning paths (`block_iomad_commerce_product_learningpaths`) [SRC].
- Docs for learning paths not fetched: end-user behaviour NOT VERIFIED.

### 6.10 Microlearning (Category A) - `block_iomad_microlearning`
Documented [DOC https://docs.iomad.org/wiki/Microlearning_threads]: threads (unique name required; edit, manage nuggets, schedule with start and optional end date, manage thread users, clone, delete), nuggets link a thread to a course section or module and their order defines the path, thread groups of users (CSV assignment with username/email, thread, group columns), import threads between companies. Delivery timing/channel and reporting are NOT described [DOC]; the source has a cron task and `nugget_schedules` table [SRC].

### 6.11 Competencies (Category A over Moodle core)
- Dashboard section: IOMAD framework settings, IOMAD template settings, assign frameworks and learning plan templates to company, competency frameworks, learning plan templates [DOC dashboard map]; tables `local_iomad_frameworks`, `_templates`, `_company_comp_frameworks`, `_company_comp_templates`, `_shared_frameworks`, `_shared_templates` [SRC]. Competency category docs page 404; behaviour NOT VERIFIED.

### 6.12 E-commerce (Category A) - `block_iomad_commerce`
Documented [DOC https://docs.iomad.org/wiki/Products_and_how_to_manage_them and .../How_to_use_the_IOMAD_ecommerce_block]:
- Products group one or more courses (manual enrolment or licence enrolment), sold singly or in bulk price bands; categories/tags; show/hide; export clones a product to a site-wide **template** set, import clones into a tenant (inaccessible courses removed); licence options (duration counted from purchase).
- Uses Moodle payment accounts and gateways; per-company payment account; shop access per tenant; orders listed per tenant with buyer, date, amount, method and products. Invoice tables exist in source (`invoices`, `invoice_items`, `product_blockprices`, `shoptags`) [SRC].
- Capabilities: admin view, add/edit/hide/delete products and manage tags are ClientAdm only; `buyitnow` and `buyinbulk` ClientAdm and CoMgr [SRC]. Shop front, basket and checkout page documentation was not available [NOT VERIFIED].

### 6.13 Certificates (Category A) - `mod_iomadcertificate`, `tool_redocerts`, completion reports
- Activity with services to issue/view/list certificates [SRC]; company certificate design overrides (Company or Company Kanji types) [DOC advanced settings]; regenerate stored certificates after name change (edit mode in completion reports, `tool_redocerts`, `local_iomad_regencert_user_course`) [DOC completion reports; SRC]; download certificates for all completers [DOC].

### 6.14 Reports (Category A) - 10 plugins
From docs and source [DOC https://docs.iomad.org/wiki/Other_IOMAD_reports, .../How_to_use_completion_reports]:
- Company overview; completion by course (filters course/department/date; graphs; actions: download certificates, clear user to allow retake, revoke unused licences; edit mode: change stored dates/grades, regenerate certificate, purge archive entries); completion by user ("Users report", incl. add manual completion record); completion by month; compliance overview (RAG colours: never enrolled, in progress, completed in date, expiring, expired); licence allocation; user licence allocations; user logins (created, last login, count); **outgoing email report** (6 months, filters template/department/date, download, resend one or all); attendance (training events).
- Export: only certificates and the email report download are documented; CSV exports NOT VERIFIED [DOC].
- Capabilities: one view capability per report; `report_users` has 7; defaults per Appendix C.

### 6.15 Policies (Category A) - `tool_iomadpolicy`
Extends Moodle policy tool: default policies for all tenants, per-company policies that replace defaults, acceptance tracking with re-acceptance on update, copy to other company; enable via Policy settings handler `tool_iomadpolicy` [DOC https://docs.iomad.org/wiki/How_to_use_the_IOMAD_Policy_tool]; 4 web services and 3 tables [SRC].

### 6.16 Custom pages (Category A) - `local_iomadcustompage`
Pages with audiences, sort order, move up/down, delete (services and tables `local_iomadcustompages`, `_audience`) [SRC]; listed on the dashboard Company tab as "IOMAD Custom pages" [DOC dashboard map]. Rendering and permission details NOT VERIFIED.

### 6.17 Authentication and SSO (Category A over core)
- `auth_iomadoidc` (OpenID Connect; tables for state, token, session id; cleanup tasks) and `auth_iomadsaml2` (SAML2, bundles SimpleSAMLphp LGPL; metadata refresh task); `local_iomad_oidc_sync` (sync task) [SRC]. Moodle `auth_oauth2`, `auth_lti` etc. are core (Checkpoint 2).
- Per-tenant URLs: docs list "How to set up different URLs per tenant" [DOC main page]; MFA how-to listed; `tool_mfa` is modified by 37 files [SRC].
- Whether OIDC settings can differ per company is NOT VERIFIED.

### 6.18 Availability restrictions (Category A) - three plugins
Restrict by **company**, by **training event** (single event or any), and by **previously completed course**; combinable with Moodle restrictions [DOC https://docs.iomad.org/wiki/How_to_use_IOMAD_availability_restriction_plugins; SRC component list].

### 6.19 Themes, branding and dashboard blocks
- Themes `iomad`, `iomadboost`, `iomadbootstrap`; per-company theme, colours, custom CSS and menus (with IOMAD themes) [DOC advanced settings; SRC].
- Blocks: company selector (switch company), welcome, my courses, online users, reports, link to dashboard, HTML text [SRC names/caps].

### 6.20 Other admin tools
`tool_checklearningrecords` (check stored learning records), `tool_redocerts`, `tool_iomadsite` (labelled "IOMAD development data generator") - purposes taken from plugin names only; NOT VERIFIED further.

---

## 7. Role-based access (IOMAD roles) - summary

IOMAD archetype counts across Category A capabilities [SRC]: clientadministrator 137, companymanager 65, companydepartmentmanager 37, manager 22, editingteacher 19, companycourseeditor 12, clientreporter 10, teacher 10, companycoursenoneditor 9, companyreporter 8, user 7, student 3, guest 1.
Observations from defaults: ClientAdm is the broadest role; DeptMgr has user/course/licence tab views but not competency management; commerce admin functions are ClientAdm only; report capabilities have separate report-only roles. Full capability-by-role table: Appendix C. Student capabilities appear only on blocks (e.g. dashboard blocks) in Category A; student-facing learning is Moodle core (Checkpoint 2).

## 8. Workflows (Checkpoint 1 subset)
Create company, departments, managers, onboard students, assign courses, share courses, licences, learning paths, training events/attendance, reports, e-commerce, microlearning, certificates are covered at feature level in section 6 from docs; step-by-step UI verification in a running 5.2.5 instance is NOT VERIFIED. Core-dependent workflows (quizzes, grading, enrolment mechanics) are Checkpoint 2.

## 9. Benefits (Checkpoint 1)
Summarised per module in section 6. Main product-level benefits: tenant isolation by company with departmental scoping; devolved administration (company/department managers); licence/expiry/compliance reporting; shop and licensing for external sale; per-tenant branding, policies and hostnames.

## 10. Limitations and dependencies
- Shared database and application-level isolation [SRC architecture; isolation not tested].
- Documentation lags 5.2 (Releases page omits it; several category pages 404 or are under construction).
- IOMAD depends on Moodle release cadence; support ends per docs table (5.1: April 2027) [DOC Releases].
- Reseller and parent/child features depend on custom role setup [DOC].
- Many IOMAD capabilities live in a custom context (`CONTEXT_COMPANY`); porting concepts to LMS-AH means re-modelling, not just copying.

## 11. Availability classification (Checkpoint 1)
All 42 components: Category A (IOMAD native, shipped in the repository, STABLE). Core-modified components: Category B (modified). No Category C/D/E items evaluated yet (Checkpoint 3). Third-party libraries found in Category A: SimpleSAMLphp (LGPL), Composer Patches (BSD), jQuery EU Cookie Law popups (MIT); others declared without licence text are NOT VERIFIED.

## 12. Licence analysis (Checkpoint 1)
- IOMAD repository: GNU GPL v3 (`COPYING.txt`) [SRC]. iomad.org licensing page describes course licences, not software licence; it does not state the software licence or commercial terms [DOC https://www.iomad.org/licensing/] - **legal review recommended** for any redistribution or commercial packaging.
- `TRADEMARK.txt` is Moodle's trademark policy (Moodle trademarks owned by Moodle Pty Ltd) [SRC]. IOMAD name/trademark terms NOT VERIFIED (iomad.org footer shows "Copyright e-Learn Design").
- GPL consequence: distributing IOMAD or derivatives means distributing source under GPL-3.0; hosting a modified version as a service is not distribution under GPL-3.0 (AGPL differs) - confirm with counsel [general legal point, NOT a verified project statement].
- iomad.org has a "Plugin Shop"; whether any IOMAD plugin is paid or separately licensed is NOT VERIFIED.

## 13. Administration and reporting (Checkpoint 1)
Scheduled tasks of IOMAD-only components (examples): email cron, manager digests (completion, expiring, warning), course expiry/not-started/not-completed reminders, licence expiry, company suspend/terminate, department/institution sync, OIDC cleanup, SAML metadata refresh, basket cleanup, microlearning cron [SRC].

## 14. Features not in core IOMAD
Not assessed yet (Checkpoint 3): proctoring, plagiarism, live classes, extra H5P types, external certificate plugins.

## 15. Source index
- https://github.com/iomad/iomad (`IOMAD_502_STABLE`); local copy `spikes/phase0/src/iomad502`
- https://github.com/moodle/moodle (`MOODLE_502_STABLE`); local copy `spikes/phase0/src/moodle502`
- Docs fetched: iomad.org dashboard map, /multi-tenancy/, /licensing/; docs.iomad.org Main_Page, Releases, Departments_and_how_to_use_them, How_to_use_parent_and_child_companies, Restrict_capabilities, Configuring_advanced_company_options, Manage_companies, Training_events_and_teaching_locations, Products_and_how_to_manage_them, How_to_use_the_IOMAD_ecommerce_block, Microlearning_threads, Other_IOMAD_reports, How_to_use_completion_reports, How_to_use_IOMAD_availability_restriction_plugins, How_to_use_the_IOMAD_Policy_tool, Licenses_and_how_to_use_them (under construction).
- Fetch failures (404): docs.iomad.org/wiki/Company, Users, Courses, Competencies.
- Key source paths: `public/version.php`; `public/local/iomad/db/{install,tasks,services,access}.php`; `public/blocks/iomad_company_admin/db/{access,services}.php`; each component's `db/access.php`.

## 16. Coverage review (partial)
- Dashboard map items (iomad.org) vs components: Company, Users, Courses, Licences, Competencies, E-Commerce, Microlearning, Reports: every item maps to a located component or page script, except details noted as NOT VERIFIED. "IOMAD Merge user accounts" -> `tool_iomadmerge`; "Recreate stored certificates" -> `tool_redocerts`; "Import completion records" -> page scripts/tool not individually traced.
- Not reviewed yet: Moodle core features (Checkpoint 2), admin/platform areas, optional plugins, role matrix for Moodle core capabilities, remaining workflows, master feature table (below is Checkpoint 1 only).

## 17. Master feature table (Checkpoint 1: IOMAD-native, partial)
See `research/checkpoint1_tables.md` (component/capability/service rows) as the data source. The consolidated one-row-per-feature table with the blank "LMS-AH selection" column will be produced in the final checkpoint so it covers core and IOMAD together.

## 18. Unverified items and further investigation
1. IOMAD 5.2 documentation does not exist or is not linked (Releases page omits 5.2).
2. Docs pages for Company, Users, Courses, Competencies categories not retrievable; Licences how-to is "under construction": licence types, user upload columns, bulk download formats, competency behaviour, learning path UX unverified.
3. Company isolation strength, parent/child visibility rules: untested.
4. No running 5.2.5 instance; all UI flows unverified; spike runs 5.1.9.
5. Custom pages, `tool_iomadsite`, `tool_checklearningrecords` purposes inferred from names/strings.
6. Whether OIDC/SAML settings can vary per company.
7. IOMAD licence/trademark/paid-plugin terms beyond GPL file: legal review.
8. Reference-tree build drift (`05.01` vs `05.00`) may inflate "modified core" slightly.
9. Master table, remaining workflows (quizzes, grading, enrolment), Moodle core, admin/platform areas, optional plugins: not started.

---

# Appendices (generated from source; Checkpoint 1)

## Appendix A. Category A components, extracted facts and capability/service/task/table lists


| Component | Path | Release | Maturity | Caps | Services | Tasks | Tables | Plugin name (lang) |
|---|---|---|---|---|---|---|---|---|
| auth_iomadoidc | `public/auth/iomadoidc` | 5.2.0 | MATURITY_STABLE | 0 | 0 | 2 | 4 | OpenID Connect |
| auth_iomadsaml2 | `public/auth/iomadsaml2` | 5.2 (Build: 20260420) | MATURITY_STABLE | 0 | 0 | 1 | 2 | SAML2 |
| availability_company | `public/availability/condition/company` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | Restriction by Company |
| availability_iomadcoursecompletion | `public/availability/condition/iomadcoursecompletion` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | Restriction by previously completed course |
| availability_trainingevent | `public/availability/condition/trainingevent` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | Restriction by Training Event |
| block_iomad_approve_access | `public/blocks/iomad_approve_access` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 3 | 2 | 0 | 1 | IOMAD Approve Training Events |
| block_iomad_commerce | `public/blocks/iomad_commerce` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 11 | 9 | 1 | 8 | IOMAD eCommerce |
| block_iomad_company_admin | `public/blocks/iomad_company_admin` | 5.2.3 (Build: 20260608) | MATURITY_STABLE | 86 | 36 | 0 | 0 | IOMAD Company / User Admin |
| block_iomad_company_selector | `public/blocks/iomad_company_selector` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 2 | 0 | 0 | 0 | iomad - Company Selector |
| block_iomad_html | `public/blocks/iomad_html` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 2 | 0 | 0 | 0 | IOMAD text |
| block_iomad_learningpath | `public/blocks/iomad_learningpath` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 6 | 13 | 1 | 5 | IOMAD learning paths |
| block_iomad_link | `public/blocks/iomad_link` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 2 | 0 | 0 | 0 | IOMAD - Link to Dashboard |
| block_iomad_microlearning | `public/blocks/iomad_microlearning` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 12 | 5 | 1 | 6 | IOMAD microlearning threads |
| block_iomad_mycourses | `public/blocks/iomad_mycourses` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 2 | 0 | 0 | 0 | My Courses |
| block_iomad_onlineusers | `public/blocks/iomad_onlineusers` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 3 | 0 | 0 | 0 | IOMAD Online users |
| block_iomad_reports | `public/blocks/iomad_reports` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 3 | 0 | 0 | 0 | IOMAD Reports |
| block_iomad_welcome | `public/blocks/iomad_welcome` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 3 | 0 | 0 | 0 | IOMAD - Welcome |
| enrol_license | `public/enrol/license` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 4 | 2 | 1 | 0 | License enrolment |
| filter_iomad | `public/filter/iomad` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | None |
| local_iomad | `public/local/iomad` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 7 | 6 | 15 | 35 | IOMAD |
| local_iomad_oidc_sync | `public/local/iomad_oidc_sync` | 5.1.3 (Build: 20250811) | MATURITY_STABLE | 2 | 0 | 1 | 1 | IOMAD OIDC sync |
| local_iomadcustompage | `public/local/iomadcustompage` | 1.0.1 | MATURITY_STABLE | 4 | 5 | 0 | 2 | Custom pages |
| local_report_attendance | `public/local/report_attendance` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | Attendance report by course |
| local_report_companies | `public/local/report_companies` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | IOMAD company overview report |
| local_report_completion | `public/local/report_completion` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | Completion report by course |
| local_report_completion_monthly | `public/local/report_completion_monthly` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | Completion report by month |
| local_report_completion_overview | `public/local/report_completion_overview` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | Completion Overview Report |
| local_report_emails | `public/local/report_emails` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 2 | 1 | 0 | 0 | Outgoing Email Report |
| local_report_license_usage | `public/local/report_license_usage` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | License Allocations Report |
| local_report_user_license_allocations | `public/local/report_user_license_allocations` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 1 | User license allocations report |
| local_report_user_logins | `public/local/report_user_logins` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 1 | User Login Report |
| local_report_users | `public/local/report_users` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 7 | 0 | 0 | 0 | Users Report |
| mod_iomadcertificate | `public/mod/iomadcertificate` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 5 | 4 | 0 | 2 | None |
| mod_trainingevent | `public/mod/trainingevent` | 5.2.3 (Build: 20251006) | MATURITY_STABLE | 8 | 0 | 1 | 2 | None |
| theme_iomad | `public/theme/iomad` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | IOMAD |
| theme_iomadboost | `public/theme/iomadboost` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | IOMAD Boost |
| theme_iomadbootstrap | `public/theme/iomadbootstrap` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | IOMAD Bootstrap |
| tool_checklearningrecords | `public/admin/tool/checklearningrecords` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | Check stored learning records |
| tool_iomadmerge | `public/admin/tool/iomadmerge` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 1 | IOMAD Merge user accounts |
| tool_iomadpolicy | `public/admin/tool/iomadpolicy` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 4 | 4 | 0 | 3 | IOMAD Policies |
| tool_iomadsite | `public/admin/tool/iomadsite` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 0 | 0 | 0 | 0 | IOMAD development data generator |
| tool_redocerts | `public/admin/tool/redocerts` | 5.2.5 (Build: 20261112) | MATURITY_STABLE | 1 | 0 | 0 | 0 | Recreate stored certificates |


## Web-service functions, scheduled tasks and tables of Category A components

### auth_iomadoidc
- services: none
- tasks: auth_iomadoidc\task\cleanup_iomadoidc_state_and_token, auth_iomadoidc\task\cleanup_iomadoidc_sid
- tables (4): auth_iomadoidc_prevlogin, auth_iomadoidc_state, auth_iomadoidc_token, auth_iomadoidc_sid
- third-party libs: none declared
### auth_iomadsaml2
- services: none
- tasks: auth_iomadsaml2\task\metadata_refresh
- tables (2): auth_iomadsaml2_kvstore, auth_iomadsaml2_idps
- third-party libs: SP metadata (?), Composer (?), Composer Patches (BSD), SimpleSamlPHP (LGPL)
### block_iomad_approve_access
- services: block_iomad_approve_access_approve, block_iomad_approve_access_deny
- tasks: none
- tables (1): block_iomad_approve_access
- third-party libs: none declared
### block_iomad_commerce
- services: block_iomad_commerce_add_to_cart, block_iomad_commerce_delete_product, block_iomad_commerce_delete_shoptag, block_iomad_commerce_export_product, block_iomad_commerce_get_products, block_iomad_commerce_import_product, block_iomad_commerce_remove_from_cart, block_iomad_commerce_reset_search, block_iomad_commerce_showhide_product
- tasks: block_iomad_commerce\task\user_basket_cleanup_task
- tables (8): block_iomad_commerce_invoices, block_iomad_commerce_invoice_items, block_iomad_commerce_product_blockprices, block_iomad_commerce_products, block_iomad_commerce_shoptags, block_iomad_commerce_product_shoptags, block_iomad_commerce_product_courses, block_iomad_commerce_product_learningpaths
- third-party libs: none declared
### block_iomad_company_admin
- services: block_iomad_company_admin_allocate_licenses, block_iomad_company_admin_assign_courses, block_iomad_company_admin_assign_users, block_iomad_company_admin_capability_delete_template, block_iomad_company_admin_check_enrolment, block_iomad_company_admin_check_token, block_iomad_company_admin_company_ecommerce, block_iomad_company_admin_create_companies, block_iomad_company_admin_create_licenses, block_iomad_company_admin_delete_company_group, block_iomad_company_admin_delete_license, block_iomad_company_admin_delete_licenses, block_iomad_company_admin_delete_training_location, block_iomad_company_admin_delete_user, block_iomad_company_admin_edit_companies, block_iomad_company_admin_edit_licenses, block_iomad_company_admin_enrol_users, block_iomad_company_admin_get_companies, block_iomad_company_admin_get_company_courses, block_iomad_company_admin_get_course_info, block_iomad_company_admin_get_department_users, block_iomad_company_admin_get_departments, block_iomad_company_admin_get_license_from_id, block_iomad_company_admin_get_license_info, block_iomad_company_admin_get_user_companies, block_iomad_company_admin_move_users, block_iomad_company_admin_reset_course_value, block_iomad_company_admin_reset_user, block_iomad_company_admin_restrict_capability, block_iomad_company_admin_suspend_company, block_iomad_company_admin_suspend_user, block_iomad_company_admin_sync_users, block_iomad_company_admin_unallocate_licenses, block_iomad_company_admin_unassign_courses, block_iomad_company_admin_unassign_users, block_iomad_company_admin_update_courses
- tasks: none
- tables (0): none
- third-party libs: none declared
### block_iomad_learningpath
- services: block_iomad_learningpath_activate, block_iomad_learningpath_addcourses, block_iomad_learningpath_addusers, block_iomad_learningpath_copypath, block_iomad_learningpath_delete_group, block_iomad_learningpath_deletepath, block_iomad_learningpath_getcourses, block_iomad_learningpath_getprospectivecourses, block_iomad_learningpath_getprospectiveusers, block_iomad_learningpath_getusers, block_iomad_learningpath_ordercourses, block_iomad_learningpath_removecourses, block_iomad_learningpath_removeusers
- tasks: \block_iomad_learningpath\task\sync_plans_from_template_learningpaths_task
- tables (5): block_iomad_learningpath, block_iomad_learningpath_courses, block_iomad_learningpath_groups, block_iomad_learningpath_users, block_iomad_learningpath_competency_templates
- third-party libs: none declared
### block_iomad_microlearning
- services: block_iomad_microlearning_clone_thread, block_iomad_microlearning_delete_group, block_iomad_microlearning_delete_nugget, block_iomad_microlearning_delete_thread, block_iomad_microlearning_move_nugget
- tasks: \block_iomad_microlearning\task\cron_task
- tables (6): block_iomad_microlearning, block_iomad_microlearning_threads, block_iomad_microlearning_nuggets, block_iomad_microlearning_nugget_schedules, block_iomad_microlearning_thread_users, block_iomad_microlearning_thread_groups
- third-party libs: none declared
### enrol_license
- services: enrol_license_enrol_user, enrol_license_get_instance_info
- tasks: enrol_license\task\cron_task
- tables (0): none
- third-party libs: none declared
### local_iomad
- services: local_iomad_clear_user_course, local_iomad_licenserevoke_user_course, local_iomad_purge_user_course, local_iomad_regencert_user_course, local_iomad_reset_user_course, local_iomad_restrict_email_template
- tasks: local_iomad\task\course_not_started_task, local_iomad\task\course_not_completed_task, local_iomad\task\course_expiry_warning_task, local_iomad\task\email_cron_task, local_iomad\task\expire_licenses_task, local_iomad\task\manager_completion_digest_task, local_iomad\task\manager_expiring_digest_task, local_iomad\task\manager_warning_digest_task, local_iomad\task\refreshlangpacks, local_iomad\task\suspend_companies_task, local_iomad\task\sync_departments_task, local_iomad\task\sync_institutions_task, local_iomad\task\terminate_companies_task, local_iomad\task\trainingevent_not_selected_task, local_iomad\task\company_license_expiring_task
- tables (35): local_iomad_companies, local_iomad_company_courses, local_iomad_company_departments, local_iomad_company_licenses, local_iomad_company_license_users, local_iomad_company_license_courses, local_iomad_company_course_groups, local_iomad_courses, local_iomad_training_locations, local_iomad_company_shared_courses, local_iomad_company_created_courses, local_iomad_company_users, local_iomad_company_role_restrictions, local_iomad_company_domains, local_iomad_company_comp_frameworks, local_iomad_company_comp_templates, local_iomad_templates, local_iomad_frameworks, local_iomad_company_shared_templates, local_iomad_company_shared_frameworks, local_iomad_company_role_templates, local_iomad_company_role_templates_caps, local_iomad_company_role_templates_ass, local_iomad_company_certificates, local_iomad_company_transient_tokens, local_iomad_company_course_options, local_iomad_company_pages, local_iomad_tracks, local_iomad_track_certs, local_iomad_email_templates, local_iomad_emails, local_iomad_email_templatesets, local_iomad_email_templateset_templates, local_iomad_email_template_strings, local_iomad_email_templateset_template_strings
- third-party libs: none declared
### local_iomad_oidc_sync
- services: none
- tasks: local_iomad_oidc_sync\task\oidc_sync_task
- tables (1): local_iomad_oidc_sync
- third-party libs: none declared
### local_iomadcustompage
- services: local_iomadcustompage_audiences_delete, local_iomadcustompage_page_delete, local_iomadcustompage_page_move_down, local_iomadcustompage_page_move_up, local_iomadcustompage_page_update_sort_order
- tasks: none
- tables (2): local_iomadcustompages, local_iomadcustompage_audience
- third-party libs: none declared
### local_report_emails
- services: local_report_emails_resend_email
- tasks: none
- tables (0): none
- third-party libs: none declared
### local_report_user_license_allocations
- services: none
- tasks: none
- tables (1): local_report_user_license_allocations
- third-party libs: none declared
### local_report_user_logins
- services: none
- tasks: none
- tables (1): local_report_user_logins
- third-party libs: none declared
### mod_iomadcertificate
- services: mod_iomadcertificate_get_iomadcertificates_by_courses, mod_iomadcertificate_get_issued_iomadcertificates, mod_iomadcertificate_issue_iomadcertificate, mod_iomadcertificate_view_iomadcertificate
- tasks: none
- tables (2): iomadcertificate, iomadcertificate_issues
- third-party libs: none declared
### mod_trainingevent
- services: none
- tasks: mod_trainingevent\task\send_reminder_emails
- tables (2): trainingevent, trainingevent_users
- third-party libs: none declared
### tool_iomadmerge
- services: none
- tasks: none
- tables (1): tool_iomadmerge
- third-party libs: none declared
### tool_iomadpolicy
- services: tool_iomadpolicy_get_iomadpolicy_version, tool_iomadpolicy_get_user_acceptances, tool_iomadpolicy_set_acceptances_status, tool_iomadpolicy_submit_accept_on_behalf
- tasks: none
- tables (3): tool_iomadpolicy, tool_iomadpolicy_versions, tool_iomadpolicy_acceptances
- third-party libs: jQuery EU Cookie Law popups (MIT)
## Appendix B. Moodle core components modified by IOMAD (48)


| Component | Path | Files differing from Moodle 5.2 | Sample differing files |
|---|---|---|---|
| tool_mfa | `public/admin/tool/mfa` | 37 | classes/local/factor/object_factor_base.php, classes/manager.php, classes/output/renderer.php, classes/plugininfo/factor.php, factor/admin/settings.php |
| tool_lp | `public/admin/tool/lp` | 7 | classes/external.php, classes/form/template_learningpaths.php, classes/output/renderer.php, classes/output/template_learningpaths_page.php, classes/output/template_learningpaths_table.php |
| mod_bigbluebuttonbn | `public/mod/bigbluebuttonbn` | 3 | classes/local/config.php, classes/settings.php, db/access.php |
| mod_book | `public/mod/book` | 3 | db/access.php, tool/importhtml/db/access.php, tool/print/db/access.php |
| auth_email | `public/auth/email` | 2 | auth.php, classes/external.php |
| availability_grade | `public/availability/condition/grade` | 2 | classes/condition.php, classes/frontend.php |
| availability_group | `public/availability/condition/group` | 2 | classes/condition.php, classes/frontend.php |
| availability_grouping | `public/availability/condition/grouping` | 2 | classes/condition.php, classes/frontend.php |
| availability_profile | `public/availability/condition/profile` | 2 | classes/condition.php, classes/frontend.php |
| mod_forum | `public/mod/forum` | 2 | classes/task/send_user_notifications.php, db/access.php |
| mod_page | `public/mod/page` | 2 | db/access.php, lib.php |
| mod_resource | `public/mod/resource` | 2 | db/access.php, lib.php |
| mod_url | `public/mod/url` | 2 | db/access.php, lib.php |
| aiplacement_courseassist | `public/ai/placement/courseassist` | 1 | db/access.php |
| availability_date | `public/availability/condition/date` | 1 | classes/frontend.php |
| block_activity_results | `public/blocks/activity_results` | 1 | block_activity_results.php |
| block_badges | `public/blocks/badges` | 1 | block_badges.php |
| block_course_list | `public/blocks/course_list` | 1 | block_course_list.php |
| block_login | `public/blocks/login` | 1 | block_login.php |
| block_online_users | `public/blocks/online_users` | 1 | classes/fetcher.php |
| block_recentlyaccesseditems | `public/blocks/recentlyaccesseditems` | 1 | classes/helper.php |
| block_starredcourses | `public/blocks/starredcourses` | 1 | classes/external.php |
| enrol_self | `public/enrol/self` | 1 | unenrolself.php |
| gradereport_grader | `public/grade/report/grader` | 1 | db/access.php |
| gradereport_user | `public/grade/report/user` | 1 | db/access.php |
| mod_assign | `public/mod/assign` | 1 | db/access.php |
| mod_choice | `public/mod/choice` | 1 | db/access.php |
| mod_data | `public/mod/data` | 1 | db/access.php |
| mod_feedback | `public/mod/feedback` | 1 | db/access.php |
| mod_glossary | `public/mod/glossary` | 1 | db/access.php |
| mod_h5pactivity | `public/mod/h5pactivity` | 1 | db/access.php |
| mod_imscp | `public/mod/imscp` | 1 | db/access.php |
| mod_label | `public/mod/label` | 1 | db/access.php |
| mod_lesson | `public/mod/lesson` | 1 | db/access.php |
| mod_lti | `public/mod/lti` | 1 | db/access.php |
| mod_quiz | `public/mod/quiz` | 1 | db/access.php |
| mod_scorm | `public/mod/scorm` | 1 | db/access.php |
| mod_subsection | `public/mod/subsection` | 1 | db/access.php |
| mod_wiki | `public/mod/wiki` | 1 | db/access.php |
| mod_workshop | `public/mod/workshop` | 1 | db/access.php |
| report_courseoverview | `public/report/courseoverview` | 1 | db/access.php |
| report_log | `public/report/log` | 1 | db/access.php |
| report_loglive | `public/report/loglive` | 1 | db/access.php |
| report_outline | `public/report/outline` | 1 | db/access.php |
| report_participation | `public/report/participation` | 1 | db/access.php |
| report_progress | `public/report/progress` | 1 | db/access.php |
| tool_generator | `public/admin/tool/generator` | 1 | maketestcourse.php |
| tool_mobile | `public/admin/tool/mobile` | 1 | classes/api.php |

## Version differences 5.1.9 -> 5.2.5

- added: aiprovider_awsbedrock, aiprovider_gemini
- removed: block_activity_modules, qtype_random, tool_moodlenet
- unmodified core components: 278


## Appendix C. IOMAD-only capability x role matrix


Legend: A = CAP_ALLOW default, P = CAP_PREVENT, X = CAP_PROHIBIT, blank = not set in the plugin default. 'clone' = permissions cloned from another capability. Defaults can be changed per site and per company (Restrict capabilities), so this is the SHIPPED default, not a guarantee of runtime behaviour.


## block_iomad_approve_access (`public/blocks/iomad_approve_access/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_approve_access:addinstance` | Add an IOMAD approve access block | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A |  |  |  |  |  |
| `block/iomad_approve_access:myaddinstance` | Add an IOMAD approve access block to my moodle page | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A |  |  |  |  |  |
| `block/iomad_approve_access:approve` | Approve access to a user to an approval activity | write | CONTEXT_BLOCK | A |  | A | A |  |  |  |  |  |  |  |  |  |

## block_iomad_commerce (`public/blocks/iomad_commerce/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_commerce:addinstance` | Add a new IOMAD Ecommerce block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:myaddinstance` | Add a new IOMAD Ecommerce block to the users dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:admin_view` | View the Ecommerce admin pages | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:add_course` | Add a product to the shop | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:edit_course` | Edit a product in the shop | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:hide_course` | Hide a product in the shop | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:buyitnow` | Access to the 'buy it now' button in the shop | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:buyinbulk` | Access to buy items in bulk in the shop | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:delete_course` | Remove a product from the shop | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:manage_default` | Manage template products | write | CONTEXT_SYSTEM | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_commerce:manage_tags` | Manage tags | write | CONTEXT_BLOCK | A |  |  |  |  |  |  |  |  |  |  |  |  |

## block_iomad_company_admin (`public/blocks/iomad_company_admin/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_company_admin:addinstance` | Add a new IOMAD company admin block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:myaddinstance` | Add a new IOMAD company admin block to the users dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:companymanagement_view` | View company management tab | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:usermanagement_view` | View the user management tab | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:coursemanagement_view` | View the course management tab | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:licensemanagement_view` | View the license management tab | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:competencymanagement_view` | View competency management tab in dashboard | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:assign_company_manager` | Assign a company manager | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:assign_department_manager` | Assign a department manager | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:assign_educator` | Assign a course educator | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:assign_company_reporter` | Assign a company reporter | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:view_my_company_email` | Unused  | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_add` | Add a company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_add_child` | Add a child company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_edit` | Edit a company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_edit_appearance` | Edit the company appearance | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_edit_restricted` | Edit the restricted company settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_edit_smtp` | Edit the company outgoing email settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_delete` | Delete a company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_view` | View list of companies | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_view_all` | View all companies | write | CONTEXT_COMPANY | A | A |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_user` | Company user form | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_manager` | Company manager form | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_course` | Add a course to a company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_course_unenrol` | Add/remove a course with existing enrolments | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:createcourse` | Create a course | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:delegatecourse` | Control if courses are editible by companies | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:deletecourses` | Delete a non-shared company course | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:deleteallcourses` | Delete any course | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:destroycourses` | Delete a non-shared company course and remove all held user data for it. | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:hideshowcourses` | Hide/show a non-shared company course. | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:hideshowallcourses` | Hide/show any company course. | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:managecourses` | Manage IOMAD course settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:manageallcourses` | Manage IOMAD course settings for all companies and courses | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:viewcourses` | View company courses | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:viewallsharedcourses` | View all closed shared courses not just parent company ones | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:user_create` | Create a user | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:user_upload` | Upload users | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_course_users` | Enrol/unenrol users on company courses | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_license_users` | Modify user license allocations | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:editusers` | Edit users in own company | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edituserpassword` | Resend password details to users in own company | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:deleteuser` | Delete users in own company | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:suspenduser` | Suspend users in own company | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:editmanagers` | Edit company managers in own company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:editallusers` | Edit users in every company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_user_profiles` | Manage all user profiles for company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:allcompany_user_profiles` | Manage all user profiles for all companies | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:export_departments` | Export company departments to a file | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:import_departments` | Import company departments from a file | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edit_all_departments` | Edit all company departments | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edit_departments` | Edit own company departments | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:assign_groups` | Assign users to company groups | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edit_groups` | Edit company course groups | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edit_licenses` | Edit company licenses | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:split_my_licenses` | Split a license to a child company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:edit_my_licenses` | Edit my company licenses | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:view_licenses` | View company licenses | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:allocate_licenses` | Allocate licenses to users | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:unallocate_licenses` | Unallocate licenses from company | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:classrooms` | Access teaching location menus | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:classrooms_add` | Add teaching locations | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:classrooms_edit` | Edit teaching locations | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:classrooms_delete` | Remove teaching locations | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:viewsuspendedusers` | View suspended users | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:suspendcompanies` | Suspend a company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:restrict_capabilities` | Restrict IOMAD role capabilties for company | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:competencyview` | View competencies from dashboard | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:manageframeworks` | Manage IOMAD competency framework settings | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:templateview` | View templates from dashboard | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_framework` | Assign competency frameworks to a company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_template` | Assign learning plan templates to a company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:managetemplates` | Manage IOMAD learning plan template settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:company_edit_certificateinfo` | Edit the company certificate options | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:canviewchildren` | Can view child companies of current company | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:downloadcertificates` | Bulk download stored certificates | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:downloadmycertificates` | Bulk download own stored certificates | write | CONTEXT_COMPANY |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `block/iomad_company_admin:editpubliclocation` | Change if a teaching location is open to all companies | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:view_editusers` | View edit users | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:companyadvancedsettings` | Edit advance company options for authetication and admin tools | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:companyauthsettings` | Edit general company authetication settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:configiomadoidc` | Configure IOMAD OIDC settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:configiomadsaml2` | Configure IOMAD SAML2 settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:configiomadoidcsync` | Configure IOMAD OIDC sync settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:configpolicies` | Configure company policy settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_admin:configmfa` | Configure company MFA settings | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |

## block_iomad_company_selector (`public/blocks/iomad_company_selector/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_company_selector:addinstance` | Add a new IOMAD company selector block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_company_selector:myaddinstance` | Add a new IOMAD company selector block to the users dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |

## block_iomad_html (`public/blocks/iomad_html/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_html:myaddinstance` (clone:moodle/my:manageblocks) | Add a new Company text block to Dashboard | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `block/iomad_html:addinstance` (clone:moodle/site:manageblocks) | Add a new Company text block | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A | A |  |  |  |  |

## block_iomad_learningpath (`public/blocks/iomad_learningpath/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_learningpath:myaddinstance` (clone:moodle/my:manageblocks) | Add learning path block to Moodle Dashboard | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `block/iomad_learningpath:addinstance` (clone:moodle/site:manageblocks) | Add learning path block | write | CONTEXT_BLOCK |  |  | A |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_learningpath:view` | View learning path | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_learningpath:view_admin` | View learning path admin pages | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_learningpath:manage` | Manage learning paths | write | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `block/iomad_learningpath:assign` | Assign users to a learning path | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |

## block_iomad_link (`public/blocks/iomad_link/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_link:addinstance` | Add a new IOMAD Dashboard link block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_link:myaddinstance` | Add a new IOMAD Dashboard link block to the users dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |

## block_iomad_microlearning (`public/blocks/iomad_microlearning/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_microlearning:addinstance` | Add a microlearning block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:myaddinstance` | Add a microlearning block to my dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:view` | View IOMAD microlearning | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:thread_clone` | Clone a microlearning thread | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:edit_threads` | Edit microlearning threads | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:import_threads` | Import micorlearning threads | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:edit_nuggets` | Edit microlearning nuggets | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:thread_delete` | Delete a microlearnng thread | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:thread_view` | View microlearning threads | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:assign_threads` | Assign a user to a microlearning thread | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:manage_groups` | Manage thread groups | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_microlearning:importgroupfromcsv` | Assign thread groups to users via CSV | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |

## block_iomad_mycourses (`public/blocks/iomad_mycourses/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_mycourses:myaddinstance` (clone:moodle/my:manageblocks) | Add am IOMAD mycourses block to my moodle | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `block/iomad_mycourses:addinstance` (clone:moodle/site:manageblocks) | Add an IOMAD mycourses block | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A | A |  |  |  |  |

## block_iomad_onlineusers (`public/blocks/iomad_onlineusers/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_onlineusers:myaddinstance` (clone:moodle/my:manageblocks) | Add a new IOMAD online users block to user's dashboard | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `block/iomad_onlineusers:addinstance` (clone:moodle/site:manageblocks) | Add a new IOMAD online users block | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A | A |  |  |  |  |
| `block/iomad_onlineusers:viewlist` | View list of online users | read | CONTEXT_BLOCK |  |  |  |  |  |  |  | A | A | A | A | A | P |

## block_iomad_reports (`public/blocks/iomad_reports/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_reports:addinstance` | Add a new IOMAD Reports block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_reports:myaddinstance` | Add a new IOMAD Reports block to the users dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_reports:view` | Access to IOMAD Reports | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## block_iomad_welcome (`public/blocks/iomad_welcome/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `block/iomad_welcome:addinstance` | Add a new IOMAD Welcome block | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_welcome:myaddinstance` | Add a new IOMAD Welcome block to the user's dashboard | read | CONTEXT_BLOCK |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `block/iomad_welcome:view` | View IOMAD Welcome | write | CONTEXT_BLOCK | A |  |  |  |  |  |  |  |  |  |  |  |  |

## enrol_license (`public/enrol/license/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `enrol/license:config` | Configure license enrol instances | write | CONTEXT_COURSE |  |  |  |  |  |  |  | A | A |  |  |  |  |
| `enrol/license:manage` | Manage enrolled users | write | CONTEXT_COURSE |  |  |  |  |  |  |  | A | A |  |  |  |  |
| `enrol/license:unenrolself` | User can unenrol themselves | write | CONTEXT_COURSE |  |  |  |  |  |  |  |  |  |  | A |  |  |
| `enrol/license:unenrol` | Unenrol users from course | write | CONTEXT_COURSE |  |  |  |  |  |  |  | A | A |  |  |  |  |

## local_iomad (`public/local/iomad/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/iomad:importtrackfrommoodle` | Import completion information from Moodle tables | write | CONTEXT_BLOCK |  |  |  |  |  |  |  | A |  |  |  |  |  |
| `local/iomad:email_list` | List email templates | read | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `local/iomad:email_edit` | Edit email templates | write | CONTEXT_COMPANY | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `local/iomad:email_delete` | Revert to default email templates | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomad:email_add` | Override Default Email Templates | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomad:email_send` | Send emails using templates | write | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomad:email_templateset_list` | List saved email template sets | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |

## local_iomad_oidc_sync (`public/local/iomad_oidc_sync/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/iomad_oidc_sync:view` | View the IOMAD OIDC sync status | read | None | A |  | A |  |  |  |  |  |  |  |  |  |  |
| `local/iomad_oidc_sync:manage` | Manage IOMAD OIDC sync settings | read | None | A |  | A |  |  |  |  |  |  |  |  |  |  |

## local_iomadcustompage (`public/local/iomadcustompage/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/iomadcustompage:edit` | Edit custom pages | write | CONTEXT_CUSTOMPAGE |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomadcustompage:editall` | Edit all custom pages | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomadcustompage:view` | View custom pages | read | CONTEXT_CUSTOMPAGE |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/iomadcustompage:create` | Create custom pages | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  |  |  |

## local_report_attendance (`public/local/report_attendance/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_attendance:view` | View course IOMAD attendance report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_companies (`public/local/report_companies/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_companies:view` | View companies report | read | CONTEXT_COMPANY | A | A |  |  |  |  |  |  |  |  |  |  |  |

## local_report_completion (`public/local/report_completion/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_completion:view` | View course IOMAD progress report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_completion_monthly (`public/local/report_completion_monthly/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_completion_monthly:view` | View the 'Completion report by month' report | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |

## local_report_completion_overview (`public/local/report_completion_overview/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_completion_overview:view` | View course completion overview report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_emails (`public/local/report_emails/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_emails:view` | View the IOMAD email report | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `local/report_emails:resend` | Resend IOMAD emails | read | CONTEXT_COMPANY | A |  | A | A |  |  |  |  |  |  |  |  |  |

## local_report_license_usage (`public/local/report_license_usage/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_license_usage:view` | View the license allocations report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_user_license_allocations (`public/local/report_user_license_allocations/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_user_license_allocations:view` | View the user license allocations report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_user_logins (`public/local/report_user_logins/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_user_logins:view` | View the IOMAD user login report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |

## local_report_users (`public/local/report_users/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `local/report_users:view` | View the users report | read | CONTEXT_COMPANY | A | A | A | A | A |  |  |  |  |  |  |  |  |
| `local/report_users:deleteentries` | Delete the user's information from a course and release any license. | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/report_users:deleteentriesfull` | Delete stored user records for a course | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/report_users:clearentries` | Clear the user's information from a course. | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/report_users:addentry` | Add a new stored course record for a user | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/report_users:redocertificates` | Regenerate stored user certificates for a course | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |
| `local/report_users:updateentries` | Update stored user records | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |

## mod_iomadcertificate (`public/mod/iomadcertificate/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mod/iomadcertificate:addinstance` (clone:moodle/course:manageactivities) |  | write | CONTEXT_COURSE |  |  |  |  |  | A |  | A | A |  |  |  |  |
| `mod/iomadcertificate:view` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A | A |  |  |
| `mod/iomadcertificate:viewother` |  | read | CONTEXT_MODULE | A |  | A | A |  |  |  |  |  |  |  |  |  |
| `mod/iomadcertificate:manage` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |
| `mod/iomadcertificate:printteacher` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A |  | A | A |  |  |  |

## mod_trainingevent (`public/mod/trainingevent/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mod/trainingevent:addinstance` (clone:moodle/course:manageactivities) |  | write | CONTEXT_COURSE |  |  |  |  |  | A |  | A | A |  |  |  |  |
| `mod/trainingevent:invite` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |
| `mod/trainingevent:add` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |
| `mod/trainingevent:addoverride` |  | read | CONTEXT_MODULE |  |  |  |  |  | A |  | A | A |  |  |  |  |
| `mod/trainingevent:viewattendees` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |
| `mod/trainingevent:viewallattendees` |  | read | CONTEXT_MODULE | A |  |  |  |  | A | A |  | A | A |  |  |  |
| `mod/trainingevent:resetattendees` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |
| `mod/trainingevent:grade` |  | read | CONTEXT_MODULE |  |  |  |  |  | A | A | A | A | A |  |  |  |

## tool_iomadpolicy (`public/admin/tool/iomadpolicy/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `tool/iomadpolicy:accept` | Agree to the policies | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  |  |  |  |  | A |  |
| `tool/iomadpolicy:acceptbehalf` | Give consent for policies on someone else's behalf | write | CONTEXT_USER |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `tool/iomadpolicy:managedocs` | Manage policies | write | CONTEXT_SYSTEM |  |  |  |  |  |  |  | A |  |  |  |  |  |
| `tool/iomadpolicy:viewacceptances` | View user agreement reports | read | CONTEXT_SYSTEM |  |  |  |  |  |  |  | A |  |  |  |  |  |

## tool_redocerts (`public/admin/tool/redocerts/db/access.php`)

| Capability | Description (lang string) | Type | Context | ClientAdm | ClientRpt | CoMgr | DeptMgr | CoRpt | CoEdTch | CoNonEdTch | Manager | EdTeacher | NonEdTeacher | Student | User | Guest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `tool/redocerts:redocertificates` | Regenerate stored user certificates for a course | read | CONTEXT_COMPANY | A |  |  |  |  |  |  |  |  |  |  |  |  |