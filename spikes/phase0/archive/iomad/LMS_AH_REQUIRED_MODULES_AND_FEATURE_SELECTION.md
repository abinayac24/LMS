# LMS-AH: Required Modules and Feature Selection (Product Fit Analysis)

Date: 2026-11-19. Analysis and recommendation only: nothing was implemented; no LMS-AH, IOMAD or Moodle source, database or plugin was changed. For review before any further work.

## 0. How to read this report (evidence vs assumption)

| Tag | Meaning |
|---|---|
| **[IOMAD-CP1]** | Verified in the Checkpoint 1 report (`IOMAD_COMPLETE_MODULE_FEATURE_CAPABILITY_INVESTIGATION.md`, section given) from IOMAD 5.2.5 source or official docs |
| **[LMS-AH]** | Verified by reading this repository (path given) |
| **[MOODLE]** | Moodle core capability stated from general Moodle knowledge; **NOT yet verified**, because Checkpoint 2 (Moodle core) has not been done. Treat as "requires verification in Checkpoint 2" |
| **[REC]** | My recommendation or judgement (not a fact) |

### Facts that differ from the task description (please confirm)
1. **Piston is not in this repository.** A search of the repo (excluding `spikes/`) finds no Piston, Judge0 or LiveKit code or configuration. Phase 0 also found it absent. So "existing Piston integration" is, in this repo, **an intended or external component, not an implemented one**. Coding assessment below is therefore "INTEGRATE (to be built as an adapter)", not "REUSE".
2. **AgnoHire/LiveKit** runs on this machine as separate containers (`agnohire-livekit`, `agnohire-postgres`, `agnohire-redis`) of another project; nothing in LMS-AH calls them yet. They are an integration target, not existing LMS-AH functionality.
3. **The "existing student portal" is a shell.** Student navigation (`frontend/src/navigation/nav.ts`) has Home plus My Learning, Training, Practice, Coding and Assessments all marked `soon: true`. Only login, forced password change, calendar and the account/credential flow exist.
4. **LMS-AH has no learning engine yet.** Existing tables (from migrations): tenants, users, memberships, roles/permissions, institutions, qualifications, programs and program-campus links, institution settings, audit, outbox, idempotency, credential deliveries, invitations, sessions, platform tables [LMS-AH `backend/alembic/versions`]. Campuses, departments, programs, academic years, semesters, batches, sections, calendar, students/faculty/trainers/staff/placement officers, enrolments and imports exist in code [LMS-AH `CLAUDE.md`, `nav.ts`]. **There are no tables for courses, lessons, assignments, quizzes, grades or progress.** Only placeholder permissions `lms.course.read/manage/lms.learning.access` exist [LMS-AH `authz/permissions.py:105-107`].
5. **Earlier decision vs this analysis.** The earlier architecture plan treated IOMAD as the learning engine. This analysis points toward building a **small native learning core in LMS-AH** and using IOMAD/Moodle only as a design reference. That is a recommendation that changes the earlier decision; it needs your explicit approval (section 10).

---

## A. Executive summary

**What LMS-AH needs from IOMAD/Moodle is a small subset: the learning core (course and curriculum, content, assignments, quizzes/exams, gradebook, completion and prerequisites, certificates, announcements/notifications, reports).** Everything IOMAD adds for *multi-tenancy and corporate training* is either already built in LMS-AH or not relevant to colleges:

- IOMAD **companies, departments, managers, role templates, per-company hostnames and branding, bulk user upload, parent/child companies** [IOMAD-CP1 §6.1-6.5] are already covered by LMS-AH tenants, the institution hierarchy (campus/department/program/batch/section), custom roles with delegation rules, tenant resolution by host and bulk import [LMS-AH `CLAUDE.md`]. **REUSE; do not rebuild or import.**
- IOMAD **licences, e-commerce shop, reseller/parent-child licence splitting, microlearning, training-event approval workflows, custom pages, account merge, company contract end/terminate, per-company policy variants** [IOMAD-CP1 §6.2, 6.7, 6.8, 6.10, 6.12, 6.16] serve corporate training sales. **EXCLUDE** (a few concepts, such as policy acceptance and trainer sessions, are kept as small native items).
- The **genuinely missing, genuinely required** parts are inherited Moodle capabilities: course structure, content, assignments, quizzes with a question bank, a gradebook, completion and restrictions, and certificates [MOODLE]. These are what LMS-AH must build, natively, on its own tenancy and RBAC.
- Three LMS-AH-specific needs are **not in IOMAD or Moodle at all** and are the real differentiators: **coding assessment (Piston)**, **placement preparation/AI interviews (AgnoHire, LiveKit)** and **performance-based learning recommendations**. They are built or integrated on top of the same core (question/assessment engine, progress, skill tags).
- **Moodle's competency frameworks, learning plans, SCORM, H5P, LTI, wiki, workshop, glossary, database activity, chat, badges, BigBlueButton** are valuable in some products but not needed for a first university release. Most are COULD or NOT REQUIRED.

**Recommended approach:** build one coherent native learning core (about 9 modules) inside LMS-AH, reusing the existing institution/people/RBAC/audit/outbox/worker/student-portal foundations, and integrate Piston and AgnoHire for coding and placement. Use IOMAD/Moodle only as a feature checklist. **Do not run IOMAD as a second system** unless you decide the build cost is unacceptable (see risk and alternative, section 10).

**Counts (Section H matrix, 109 features):** 47 MUST, 23 SHOULD, 18 COULD, 5 EXISTING, 16 NOT REQUIRED; 16 excluded outright.

---

## B. Selected module list

Priority: MVP = first release, P2 = Phase 2, P3 = Phase 3.
Approach: B = Build natively, R = Reuse, I = Integrate, D = Defer, X = Exclude.

| # | Module | Required features (summary) | Priority | Roles | Approach | Reason |
|---|---|---|---|---|---|---|
| M1 | Course and curriculum | Course catalogue, course offered to batch/section per semester, units/lessons structure, ordering, visibility/publish, duplicate course | MVP | Admin, Faculty, Student | B (on R hierarchy) | Core of the product; hierarchy already exists, courses do not |
| M2 | Learning content | Rich text pages, files/PDF, video (URL/upload), links, folders, content access rules, content completion | MVP | Faculty, Student | B | Needed to deliver learning; needs object storage (not yet built) |
| M3 | Course access and enrolment | Course access derived from batch/section enrolment and faculty assignments; manual add/remove; groups = sections | MVP | Admin, Faculty, Student | R + small B | `student_enrollments` and scoped faculty grants already exist |
| M4 | Assignments | Create with due/late rules, file and text submission, grading, rubric/feedback, resubmission, return | MVP | Faculty, Student | B | Required assessment type |
| M5 | Question bank and quizzes/exams | Question bank, MCQ single/multi, true/false, numeric, short answer, matching, essay, random selection, timed, attempt limits, availability window, auto and manual grading, negative marking, review | MVP | Faculty, Student, Admin | B | Core requirement (online exams) |
| M6 | Gradebook and transcripts | Grade items, categories and weights, grading scales, publish/release, student grade view, semester result/transcript | MVP (gradebook), P2 (transcript) | Faculty, Student, Admin | B | University need; Moodle gradebook is course-centric, transcripts need native academic logic |
| M7 | Progress, completion and prerequisites | Completion rules, progress per student/course, activity locking by date/completion/prerequisite | MVP | Student, Faculty | B | Required for "track progress" and sequenced learning |
| M8 | Coding practice and assessment | Coding problem library, test cases, submit-run-grade, coding questions inside quizzes, results to gradebook | MVP (basic), P2 (advanced) | Student, Faculty | I (Piston adapter) + B | Not in Moodle; Piston not yet integrated in repo |
| M9 | Placement preparation | Aptitude practice (reuse quiz engine), technical and HR interview practice, readiness tracking | P2 | Student, Faculty, Placement officer | I (AgnoHire/LiveKit) + R quiz engine | AgnoHire already owns interview/voice capability |
| M10 | Recommendations (AI) | Skill/topic tags, weakness detection from results, suggested materials | P3 | Student, Faculty | B | Differentiator; needs M5-M7 data first |
| M11 | Certificates | Template, issue on completion/threshold, verification code/QR, download, revoke | P2 | Student, Admin | B | Stated objective; small module |
| M12 | Communication | Course announcements, notifications (in-app and email), deadline reminders, Q&A/discussion forum | MVP (announcements, notifications), P2 (forum) | All | B + R (notifications/outbox) | Outbox, SMTP and worker exist; no notification centre yet |
| M13 | Calendar and attendance | Course deadlines on existing academic calendar; class attendance sessions | MVP (deadlines), P2 (attendance) | All | R + B | Calendar exists; attendance is a college need not covered by IOMAD attendance (training events) |
| M14 | Reports and analytics | Student progress and grades, course reports, faculty activity, institution dashboard, exports | MVP (basic), P2/P3 (analytics) | Admin, Faculty, Student | B (+ R export) | Stated objective; existing export and audit patterns reusable |
| M15 | Platform and governance | Tenancy, RBAC, audit, outbox/worker, branding, bulk import, SSO | R | Platform, Admin | R | Already built; add learning permissions only |

---

## C. Feature-level selection (per module)

Legend per feature: Priority (MUST / SHOULD / COULD / NOT REQUIRED / EXISTING-REUSE-INTEGRATE) and approach. Evidence column: IOMAD-CP1 section (IOMAD-native), MOODLE (core, to verify), LMS-AH (existing). Full row-by-row justification with dependencies is in section H.

### M1 Course and curriculum
- MUST: create/edit/archive course; link to department, program, semester; offer course to batch and section; unit/lesson hierarchy with ordering; publish/unpublish; student visibility by enrolment; course code/credits; assign faculty.
- SHOULD: duplicate course or template for next semester; copy content between offerings; course search and filters.
- COULD: course categories beyond department/program; backup/restore as export file; multiple course formats.
- NOT REQUIRED: Moodle course formats (weeks/social/single-activity) beyond one structure; Moodle course categories as a separate tree (department/program already exist).
- EXCLUDE from IOMAD: company-shared courses and "sharing between companies" (each tenant owns its courses; cross-institution sharing is a later marketplace idea).

### M2 Learning content
- MUST: rich text page; file/PDF/slide upload; video by URL/embed; external link; folder/grouping; mark complete on view; download control.
- SHOULD: video upload with streaming (needs object storage and processing); resource availability dates.
- COULD: H5P interactive content; SCORM package import; LTI external tool; content bank (reuse library); interactive video.
- NOT REQUIRED (initially): wiki, glossary, database activity, workshop peer assessment, IMS content package.

### M3 Course access and enrolment
- EXISTING/REUSE: student enrolment into batch/section and faculty/trainer section assignments grant course access; scoped RBAC.
- MUST (small build): derive course roster from enrolment; manual add/remove with audit; late joiners.
- NOT REQUIRED: self-enrolment, key-based enrolment, guest access, licence enrolment, cohort sync (batch already a cohort), meta-course links.

### M4 Assignments
- MUST: create assignment; due date and cut-off; late rules; file/online-text submission; grading with marks and feedback; return to student; submission status view.
- SHOULD: rubric grading; resubmission; group submission by section; annotation/inline comments.
- COULD: plagiarism-checker integration; offline marking worksheet; peer assessment.

### M5 Quizzes, question bank and exams
- MUST: question bank per course/department with categories and tags; types single-choice, multiple-select, true/false, numeric, short answer, matching, essay (manual), coding (see M8); random selection from category; shuffling; timer; availability window; attempt limit; auto-grade; manual grade of essays; show results/review policy; negative marking and partial marks.
- SHOULD: question versioning, statistics (difficulty/discrimination), import/export (GIFT/CSV), password/IP restriction, tab-switch/focus logging, bulk regrade.
- COULD: proctoring integration, adaptive quizzes, calculated/formula question types, drag-and-drop types.

### M6 Gradebook and transcripts
- MUST: grade items from assignments, quizzes and coding tasks; categories and weighted totals; grading scale; internal marks; publish control; student "my grades"; export grades.
- SHOULD (P2): semester result sheet, CGPA/credits, transcript PDF, grade override with audit, grade change history.
- COULD: outcomes mapping, external exam marks import.

### M7 Progress, completion, prerequisites
- MUST: per-activity completion (view/submit/pass), course completion rule, student progress bar, faculty progress view; availability restrictions by date and by prior completion.
- SHOULD: course prerequisites across semesters, program-level progress.
- COULD: IOMAD learning paths (curriculum sequences); competency-linked completion.

### M8 Coding practice and assessment
- MUST (via Piston adapter): problem with statement, languages, test cases (public/hidden), run and submit, verdict, time/memory limits, score to gradebook.
- SHOULD: problem library by topic/difficulty, coding question inside quizzes/exams, submission history, leaderboard (optional).
- COULD: plagiarism detection between submissions, contest mode.
- Risk: Piston is not yet integrated in this repo; needs privileged container and cgroup v2 (Phase 0 finding).

### M9 Placement preparation
- SHOULD (P2): aptitude practice sets (quiz engine with topic tags); technical interview and HR interview practice through AgnoHire/LiveKit; readiness score; placement officer view (placement officer role already exists in LMS-AH).
- COULD: company-wise preparation tracks, mock drives.

### M10 Recommendations (AI)
- COULD/P3: skill and topic tags on questions and lessons (a small subset of Moodle competencies); weakness detection from quiz/coding results; recommended material list; faculty-visible reasoning. Depends on M2, M5, M7, M8.

### M11 Certificates
- SHOULD (P2): certificate template with tenant branding; issue on course completion or minimum grade; unique verification code and public verify page; PDF; revoke/reissue after name change.
- NOT REQUIRED: IOMAD "Company Kanji" certificate designs and certificate-per-company overrides beyond tenant branding.

### M12 Communication
- MUST: course announcements; in-app notifications; email notifications through existing outbox/SMTP; deadline reminders.
- SHOULD: Q&A/discussion forum per course.
- COULD: private messaging, group messaging, live class link integration (Google Meet/Zoom/BBB).
- NOT REQUIRED: real-time chat, blogs, RSS, tags.

### M13 Calendar and attendance
- MUST: show assignment/quiz deadlines on the existing calendar.
- SHOULD (P2): class attendance by section and session, attendance percentage, low-attendance flag.
- NOT REQUIRED: IOMAD training-event booking/approval workflow and its location clash checks.

### M14 Reports and analytics
- MUST: student progress and grade report, course completion report, assignment/quiz submission status, export (CSV, existing export pattern), per-student activity.
- SHOULD (P2): faculty activity, department/program summaries, attendance report.
- COULD (P3): institution analytics dashboard, at-risk student indicators.
- NOT REQUIRED: IOMAD compliance RAG overview, licence reports, outgoing email report, company overview report, user login report (use audit/email logs where needed).

### M15 Platform and governance (existing)
- EXISTING: tenancy and RLS, host resolution, RBAC/ABAC and custom roles, audit with before/after, outbox and ARQ worker, SMTP, bulk student import, credential delivery, portals, rate limiting, idempotency, export.
- SHOULD (small): terms/policy acceptance per institution; SSO via OIDC/SAML per institution (P3).
- COULD: multi-language, mobile app.

---

## D. Excluded features (with reasons)

| Excluded feature | Source | Reason |
|---|---|---|
| Companies, parent/child companies, reseller model | IOMAD-CP1 §6.1-6.2 | Already covered by tenants and the institution hierarchy; resellers not in scope |
| Company managers, department-manager roles, role templates, "Restrict capabilities" | IOMAD-CP1 §6.4 | LMS-AH has custom roles, scoped assignments and delegation rules |
| Per-company hostnames and branding, theme packages | IOMAD-CP1 §6.1, 6.19 | Tenant host resolution and institution branding exist |
| Licences, licence enrolment, licence reports | IOMAD-CP1 §6.7 | Corporate seat-selling concept; colleges enrol by batch |
| E-commerce, products, orders, payment accounts | IOMAD-CP1 §6.12 | Not a college LMS need; large dependency surface (payments) |
| Microlearning threads and nuggets | IOMAD-CP1 §6.10 | Not required for degree courses; revisit only for placement prep |
| Training events, teaching-location booking, approval workflows | IOMAD-CP1 §6.8 | Corporate classroom booking; replaced by sections/attendance |
| Course validity/expiry, contract end/terminate, compliance RAG reports | IOMAD-CP1 §6.1, 6.14 | Compliance-training feature, not academic |
| IOMAD custom pages, dashboard blocks, welcome/link/HTML blocks | IOMAD-CP1 §6.16, 6.19 | Product UI is built natively in React |
| Account merge tool | IOMAD-CP1 §6.5 | Users are tenant-bound with institutional emails; merging is risky for RLS |
| `tool_iomadsite` data generator, `tool_checklearningrecords` | IOMAD-CP1 §6.20 | Development/maintenance tools |
| Moodle wiki, glossary, database activity, workshop, chat, blogs, RSS, tags | MOODLE | Low value for first release |
| Moodle course formats other than one structure; IMS content package | MOODLE | Unnecessary variety |
| Moodle badges and full competency frameworks/learning plans | MOODLE | Replaced by simple skill tags (M10) and certificates |
| Moodle web-service layer, mobile app plugin, theming engine | MOODLE | FastAPI and React replace them |
| Moodle plugin management and site administration screens | MOODLE | Platform admin and institution admin screens exist |

---

## E. Existing functionality mapping

| Need | Already in LMS-AH (evidence) | Gap |
|---|---|---|
| Multi-tenancy and isolation | Forced RLS, tenant resolver, composite FKs, golden A/B isolation tests [LMS-AH `CLAUDE.md`] | New learning tables must follow the same pattern |
| Institution structure | Campuses, departments, qualifications, programs, years, semesters, batches, sections, calendar [LMS-AH `nav.ts`, `modules/institution`] | Courses attached to semester/program/section |
| People | Students, faculty, trainers, staff, department heads, placement officers, bulk import, credential delivery [LMS-AH `modules/people`] | None for MVP |
| Roles and permissions | Custom roles, scoped assignments, delegation, inactive roles, permission cache [LMS-AH `modules/people/roles.py`] | New `learning.*`/`assessment.*` permission keys |
| Enrolment | `student_enrollments`, faculty/trainer section grants [LMS-AH] | Course roster derivation |
| Notifications | Outbox, ARQ, SMTP, templates [LMS-AH `modules/notifications`, `workers`] | In-app notification centre not built |
| Audit, idempotency, rate limit, export | Present [LMS-AH `CLAUDE.md`] | Reuse as-is |
| Student portal | Separate bundle/port, own cookie, `X-Portal` rule [LMS-AH] | All learner screens are "coming soon" |
| Branding/profile | Institution profile and branding fields [LMS-AH] | Logo upload not built; object storage missing |
| Object storage | `ObjectStorage` protocol and local disk only [LMS-AH `core/storage.py`] | S3 adapter not built; required for content/submissions |
| Coding execution | **Not found in repo** | Piston adapter needed |
| Interview/voice AI | **Not in repo**; AgnoHire/LiveKit run separately | Integration contract needed |
| Password reset, MFA | Not built | Password reset needed before wide rollout |

---

## F. Dependency mapping and implementation order

```
Existing foundations (tenancy, RBAC, structure, people, outbox, student shell)
   |
   +--> Object storage (S3 adapter) --> M2 Content, M4 Submissions
   |
   v
M1 Course and curriculum --> M3 Course access --> M2 Content --> M7 Completion and prerequisites
   |                                                    |
   |                                                    v
   +--> M5 Question bank and quizzes ----------------> M6 Gradebook --> Transcripts, M14 Reports
   +--> M4 Assignments ------------------------------> M6
   +--> M8 Coding (Piston adapter) ------------------> M5 (coding questions) and M6
   +--> M12 Announcements/notifications (outbox) ----> all modules
M5 + M7 + M8 data --> M10 Recommendations;  M5 --> M9 Placement (+ AgnoHire)
M7 completion/grade --> M11 Certificates
Calendar (existing) --> M13 deadlines;  sections --> attendance
```

Recommended order: (1) learning permissions and object storage; (2) M1+M3; (3) M2; (4) M7 completion; (5) M5 question bank and quizzes; (6) M4 assignments; (7) M6 gradebook; (8) M12 announcements/notifications; (9) M14 basic reports; (10) M8 coding; then Phase 2 and 3.

---

## G. MVP and future roadmap

**MVP (first release):** M1 course/curriculum; M3 course access; M2 content (pages, files, video links); M7 completion and date/completion restrictions; M4 assignments (file/text, grading, feedback); M5 quizzes/exams with question bank (core question types, randomisation, timer, attempts, auto and manual grading); M6 gradebook (items, weights, scales, publish, student view); M8 basic coding practice and coding questions (Piston adapter); M12 announcements, notifications, reminders; M13 deadlines on calendar; M14 basic progress, grade, completion reports; new learning permissions; object storage.

**Phase 2:** rubrics and resubmission; question statistics and bulk regrade; transcripts/CGPA; certificates; discussion forum; attendance; faculty and department reports; course duplication; placement preparation (aptitude sets, interview practice via AgnoHire/LiveKit); exam integrity features (focus logging, access rules); terms/policy acceptance; password reset and MFA (platform prerequisites).

**Phase 3:** AI recommendations; institution analytics and at-risk indicators; H5P/SCORM/LTI import; plagiarism integration; proctoring; institutional SSO (OIDC/SAML); multi-language; mobile app; live-class integration; adaptive quizzes; competency-linked outcomes if the institution needs accreditation mapping.

---

## H. Final master selection matrix

Priority key: MUST, SHOULD, COULD, NOT REQUIRED, EXISTING (reuse/integrate). Action: Build / Reuse / Integrate / Defer / Exclude. Evidence: IOMAD-CP1 = Checkpoint 1 report section, MOODLE = unverified core knowledge (Checkpoint 2), LMS-AH = repository path, REC = recommendation.

| ID | Module | Feature | Priority | Target user | Business justification | Action | Dependencies | Evidence |
|---|---|---|---|---|---|---|---|---|
| F001 | M1 Course | Course create/edit/archive | MUST | Admin, Faculty | Core LMS entity | Build | Programs, semesters | MOODLE; LMS-AH institution modules |
| F002 | M1 Course | Link course to program/semester/department | MUST | Admin | Academic structure | Build | Existing hierarchy | LMS-AH `modules/institution` |
| F003 | M1 Course | Offer course to batch/section | MUST | Admin, Faculty | Who studies what | Build | F002, enrolments | LMS-AH `student_enrollments` |
| F004 | M1 Course | Units/lessons hierarchy and ordering | MUST | Faculty | Curriculum delivery | Build | F001 | MOODLE |
| F005 | M1 Course | Publish/unpublish and visibility | MUST | Faculty | Controlled release | Build | F001 | MOODLE |
| F006 | M1 Course | Assign faculty to course/section | MUST | Admin | Teaching ownership | Reuse | Existing faculty-section grants | LMS-AH `CLAUDE.md` |
| F007 | M1 Course | Course duplication/template | SHOULD | Faculty | Reuse across semesters | Build | F001, F004 | MOODLE |
| F008 | M1 Course | Backup/restore file | COULD | Admin | Portability | Defer | F001 | MOODLE |
| F009 | M1 Course | Multiple course formats | NOT REQUIRED | - | One structure suffices | Exclude | - | MOODLE |
| F010 | M1 Course | Separate course category tree | NOT REQUIRED | - | Department/program exist | Exclude | - | LMS-AH hierarchy |
| F011 | M1 Course | Share courses between companies/tenants | NOT REQUIRED | - | Tenant data isolation | Exclude | - | IOMAD-CP1 §6.6 |
| F020 | M2 Content | Rich text page | MUST | Faculty, Student | Core content | Build | F004 | MOODLE |
| F021 | M2 Content | File/PDF/slides upload | MUST | Faculty, Student | Materials | Build | Object storage | LMS-AH `core/storage.py` |
| F022 | M2 Content | Video by URL/embed | MUST | Faculty, Student | Video lessons | Build | F004 | MOODLE |
| F023 | M2 Content | External link, folder | MUST | Faculty | Resource organisation | Build | F004 | MOODLE |
| F024 | M2 Content | Video upload and streaming | SHOULD | Faculty | Self-hosted video | Defer | Storage, transcoding | REC |
| F025 | M2 Content | H5P interactive content | COULD | Faculty | Interactivity | Defer | Content storage | MOODLE |
| F026 | M2 Content | SCORM import | COULD | Admin | Legacy content | Defer | Completion | MOODLE |
| F027 | M2 Content | LTI external tools | COULD | Admin | Third-party tools | Defer | SSO | MOODLE |
| F028 | M2 Content | Content bank | NOT REQUIRED | - | Course duplication covers reuse | Exclude | - | MOODLE |
| F029 | M2 Content | Wiki, glossary, database activity, workshop | NOT REQUIRED | - | Low value | Exclude | - | MOODLE |
| F040 | M3 Access | Roster from batch/section enrolment | MUST | Admin, Student | Access control | Reuse+Build | F003 | LMS-AH enrolments |
| F041 | M3 Access | Manual add/remove with audit | MUST | Admin, Faculty | Exceptions handling | Build | F040 | LMS-AH audit |
| F042 | M3 Access | Groups = sections | MUST | Faculty | Section teaching | Reuse | Sections | LMS-AH |
| F043 | M3 Access | Self-enrolment and enrolment keys | NOT REQUIRED | - | Institution-controlled enrolment | Exclude | - | MOODLE |
| F044 | M3 Access | Licence enrolment | NOT REQUIRED | - | Corporate model | Exclude | - | IOMAD-CP1 §6.7 |
| F045 | M3 Access | Guest access | NOT REQUIRED | - | Privacy | Exclude | - | MOODLE |
| F060 | M4 Assignment | Create with due/cut-off/late rules | MUST | Faculty | Coursework | Build | F004, storage | MOODLE |
| F061 | M4 Assignment | File and online-text submission | MUST | Student | Submissions | Build | Object storage | MOODLE |
| F062 | M4 Assignment | Marks and feedback, return | MUST | Faculty, Student | Assessment | Build | F060, M6 | MOODLE |
| F063 | M4 Assignment | Submission status view | MUST | Faculty | Tracking | Build | F061 | MOODLE |
| F064 | M4 Assignment | Rubric/marking guide | SHOULD | Faculty | Consistent grading | Build | F062 | MOODLE |
| F065 | M4 Assignment | Resubmission and attempts | SHOULD | Student | Learning loops | Build | F061 | MOODLE |
| F066 | M4 Assignment | Plagiarism integration | COULD | Faculty | Integrity | Defer | F061 | MOODLE (optional plugin) |
| F067 | M4 Assignment | Peer assessment | COULD | Student | Collaborative learning | Defer | F061 | MOODLE |
| F080 | M5 Quiz | Question bank with categories and tags | MUST | Faculty | Reuse of questions | Build | Courses | MOODLE |
| F081 | M5 Quiz | Single/multi choice, true/false | MUST | Faculty, Student | Objective exams | Build | F080 | MOODLE |
| F082 | M5 Quiz | Numeric, short answer, matching | MUST | Faculty | Variety | Build | F080 | MOODLE |
| F083 | M5 Quiz | Essay with manual grading | MUST | Faculty | Subjective exams | Build | F080 | MOODLE |
| F084 | M5 Quiz | Random questions from category, shuffle | MUST | Faculty | Anti-copying | Build | F080 | MOODLE |
| F085 | M5 Quiz | Timer, window, attempt limit | MUST | Faculty | Exam control | Build | F086 | MOODLE |
| F086 | M5 Quiz | Auto grading, partial marks, negative marking | MUST | Faculty | Scoring rules | Build | F081 | MOODLE |
| F087 | M5 Quiz | Review/feedback policy | MUST | Student | Learning feedback | Build | F086 | MOODLE |
| F088 | M5 Quiz | Question statistics | SHOULD | Faculty | Quality of exams | Build | Attempts data | MOODLE |
| F089 | M5 Quiz | Question import/export | SHOULD | Faculty | Migration | Build | F080 | MOODLE |
| F090 | M5 Quiz | Focus/tab-switch logging, access rules | SHOULD | Faculty | Basic integrity | Build | F085 | REC |
| F091 | M5 Quiz | Proctoring integration | COULD | Admin | High-stakes exams | Defer | F090 | MOODLE (external) |
| F092 | M5 Quiz | Adaptive and formula questions | COULD | Faculty | Advanced | Defer | F080 | MOODLE |
| F100 | M6 Gradebook | Grade items from all assessments | MUST | System | Single source of grades | Build | M4, M5, M8 | MOODLE |
| F101 | M6 Gradebook | Categories and weighted totals | MUST | Faculty | Internal marks policy | Build | F100 | MOODLE |
| F102 | M6 Gradebook | Grading scales | MUST | Admin | Institutional grading | Build | F100 | MOODLE |
| F103 | M6 Gradebook | Publish control, student my-grades | MUST | Faculty, Student | Result release | Build | F100 | MOODLE |
| F104 | M6 Gradebook | Grade export | MUST | Faculty | Offline records | Reuse | Export pattern | LMS-AH `crud/export.py` |
| F105 | M6 Gradebook | Semester result/CGPA/transcript | SHOULD | Admin, Student | University requirement | Build | F100, credits | REC (Moodle lacks transcripts) |
| F106 | M6 Gradebook | Grade change history | SHOULD | Admin | Audit | Reuse | Audit | LMS-AH audit |
| F107 | M6 Gradebook | Outcomes mapping | COULD | Admin | Accreditation | Defer | Skill tags | MOODLE |
| F120 | M7 Progress | Activity completion (view/submit/pass) | MUST | Student | Progress | Build | M2, M4, M5 | MOODLE |
| F121 | M7 Progress | Course completion rules | MUST | Faculty | Completion/certificates | Build | F120 | MOODLE |
| F122 | M7 Progress | Progress views (student, faculty) | MUST | Student, Faculty | Tracking | Build | F120 | MOODLE |
| F123 | M7 Progress | Restrict by date/completion/grade | MUST | Faculty | Sequenced learning | Build | F120 | MOODLE; IOMAD-CP1 §6.18 |
| F124 | M7 Progress | Course prerequisites across semesters | SHOULD | Admin | Curriculum rules | Build | F121, program | REC |
| F125 | M7 Progress | Learning paths | COULD | Admin | Curriculum sequences | Defer | F124 | IOMAD-CP1 §6.9 |
| F126 | M7 Progress | Company/training-event restrictions | NOT REQUIRED | - | Corporate | Exclude | - | IOMAD-CP1 §6.18 |
| F140 | M8 Coding | Piston adapter (run/test in sandbox) | MUST | Student, Faculty | Coding practice | Integrate | Piston host | Phase 0 findings; not in repo |
| F141 | M8 Coding | Coding problem with test cases and limits | MUST | Faculty | Assessments | Build | F140 | REC |
| F142 | M8 Coding | Submit, verdict, score to gradebook | MUST | Student | Coding assessment | Build | F140, M6 | REC |
| F143 | M8 Coding | Coding questions inside exams | SHOULD | Faculty | Exams | Build | M5, F140 | REC |
| F144 | M8 Coding | Problem library by topic/difficulty | SHOULD | Student | Practice | Build | F141 | REC |
| F145 | M8 Coding | Similarity/plagiarism check | COULD | Faculty | Integrity | Defer | F142 | REC |
| F160 | M9 Placement | Aptitude practice sets | SHOULD | Student | Placement prep | Reuse quiz engine | M5 | REC |
| F161 | M9 Placement | Technical and HR interview practice | SHOULD | Student, Placement officer | Placement | Integrate | AgnoHire, LiveKit | Project context |
| F162 | M9 Placement | Readiness tracking | SHOULD | Student, Faculty | Progress | Build | F160, F161 | REC |
| F180 | M10 AI | Skill/topic tags on content and questions | COULD | Faculty | Basis for recommendations | Build | M2, M5 | REC |
| F181 | M10 AI | Weakness detection and recommendations | COULD | Student | Personalised learning | Build | F180, M7 | REC |
| F182 | M10 AI | Moodle competency frameworks and learning plans | NOT REQUIRED | - | Heavy for the goal | Exclude | - | IOMAD-CP1 §6.11 |
| F200 | M11 Cert | Template, issue on completion/grade | SHOULD | Student, Admin | Stated objective | Build | F121 | IOMAD-CP1 §6.13 |
| F201 | M11 Cert | Verification code and public check | SHOULD | Admin | Trust | Build | F200 | REC |
| F202 | M11 Cert | Revoke/reissue | SHOULD | Admin | Corrections | Build | F200 | IOMAD-CP1 §6.13 |
| F203 | M11 Cert | Badges | NOT REQUIRED | - | Certificates suffice | Exclude | - | MOODLE |
| F220 | M12 Comms | Course announcements | MUST | Faculty, Student | Communication | Build | M1 | MOODLE |
| F221 | M12 Comms | In-app notification centre | MUST | All | Awareness | Build | Outbox | LMS-AH (not built) |
| F222 | M12 Comms | Email notifications and deadline reminders | MUST | All | Engagement | Reuse | Outbox, SMTP | LMS-AH `modules/notifications` |
| F223 | M12 Comms | Course Q&A/discussion forum | SHOULD | Student, Faculty | Peer discussion | Build | M1 | MOODLE |
| F224 | M12 Comms | Private messaging | COULD | All | Direct contact | Defer | F221 | MOODLE |
| F225 | M12 Comms | Live class integration | COULD | Faculty | Online classes | Integrate | External provider | MOODLE |
| F226 | M12 Comms | Real-time chat, blogs, RSS | NOT REQUIRED | - | Low value | Exclude | - | MOODLE |
| F240 | M13 Calendar | Deadlines on existing calendar | MUST | Student, Faculty | Planning | Reuse | Calendar | LMS-AH `institution/events.py` |
| F241 | M13 Calendar | Class attendance by section | SHOULD | Faculty, Admin | College requirement | Build | Sections | REC |
| F242 | M13 Calendar | Training-event approval/booking | NOT REQUIRED | - | Corporate | Exclude | - | IOMAD-CP1 §6.8 |
| F260 | M14 Reports | Student progress and grade report | MUST | Faculty, Student | Objective | Build | M6, M7 | REC |
| F261 | M14 Reports | Course completion report | MUST | Faculty, Admin | Objective | Build | F121 | IOMAD-CP1 §6.14 (concept) |
| F262 | M14 Reports | Submission status reports | MUST | Faculty | Follow-up | Build | M4, M5 | REC |
| F263 | M14 Reports | CSV export | MUST | Admin, Faculty | Records | Reuse | Export pattern | LMS-AH `crud/export.py` |
| F264 | M14 Reports | Faculty and department summaries | SHOULD | Admin | Oversight | Build | F260 | REC |
| F265 | M14 Reports | Institution analytics, at-risk flags | COULD | Admin | Insight | Defer | F260, F181 | REC |
| F266 | M14 Reports | Licence, e-mail, login, compliance RAG, company overview reports | NOT REQUIRED | - | Corporate | Exclude | - | IOMAD-CP1 §6.14 |
| F280 | M15 Platform | Tenancy and RLS | EXISTING | Platform | Isolation | Reuse | - | LMS-AH `CLAUDE.md` |
| F281 | M15 Platform | Custom roles and scoped assignments | EXISTING | Admin | Permissions | Reuse | New learning keys | LMS-AH `people/roles.py` |
| F282 | M15 Platform | Audit, idempotency, rate limit | EXISTING | Admin | Governance | Reuse | - | LMS-AH |
| F283 | M15 Platform | Bulk import and credential delivery | EXISTING | Admin | Onboarding | Reuse | - | LMS-AH `people/imports.py` |
| F284 | M15 Platform | Institution branding | EXISTING | Admin | Tenant identity | Reuse | Storage for logos | LMS-AH |
| F285 | M15 Platform | Policy/terms acceptance per institution | SHOULD | Admin, All | Compliance | Build | Users | IOMAD-CP1 §6.15 |
| F286 | M15 Platform | OIDC/SAML SSO | COULD | Admin | Institution SSO | Defer | Auth module | IOMAD-CP1 §6.17 |
| F287 | M15 Platform | MFA | SHOULD | Admin, Faculty | Security | Build | Auth | LMS-AH (not built) |
| F288 | M15 Platform | Password reset | MUST | All | Account recovery | Build | SMTP | LMS-AH (not built) |
| F289 | M15 Platform | Object storage (S3 adapter) | MUST | All | Uploads | Build | `core/storage.py` | LMS-AH |
| F290 | M15 Platform | Account merge, custom pages, themes, dashboard blocks | NOT REQUIRED | - | Not needed | Exclude | - | IOMAD-CP1 §6.5, 6.16, 6.19 |
| F291 | M15 Platform | Moodle web services, mobile plugin | NOT REQUIRED | - | FastAPI replaces | Exclude | - | MOODLE |
| F292 | M15 Platform | Multi-language, mobile app | COULD | All | Reach | Defer | UI | REC |

**Totals (109 matrix rows):** by priority: MUST 47, SHOULD 23, COULD 18, EXISTING 5, NOT REQUIRED 16. By action: Build 60, Reuse 12 (plus 2 mixed reuse-and-build), Integrate 3, Defer 16, Exclude 16.

---

## 9. Risks and open questions needing your decision

1. **Native core vs running IOMAD.** Native build costs more engineering (the learning core is large) but gives one data model under RLS, one permission system, one student portal, and no GPL/ops/PHP dependency. Running IOMAD gives the learning engine sooner but duplicates tenancy, roles and structure and needs SSO and sync. A hybrid (IOMAD for authoring/quizzes, LMS-AH for everything else) remains possible but creates the sync and isolation problems documented in Phase 0. **[REC: native core, approved explicitly by you, because LMS-AH already owns the hard multi-tenant parts.]**
2. **Piston** is not in the repo: confirm where it lives, how it will be hosted (privileged container, cgroup v2) and the contract for the adapter.
3. **AgnoHire/LiveKit** integration contract (auth, tenant mapping, results) is undefined.
4. **Moodle core evidence is unverified** (Checkpoint 2). If you want every [MOODLE] row validated against Moodle 5.2 source before any build decision, run Checkpoint 2 first.
5. **Object storage and password reset** are prerequisites for MVP.
6. **Transcript/CGPA rules** are institution-specific; need a grading-policy interview with a sample institution.
7. Academic specifics not covered by IOMAD/Moodle (credits, internal/external marks, re-evaluation, backlog/arrear handling) need requirements gathering and are not scoped here.
