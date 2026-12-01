# IOMAD Phase 0 Spike Findings (HISTORICAL ARCHIVE)

**Status: historical record. IOMAD was rejected; LMS-AH is being built natively. Do not treat this file as current guidance.**

This file holds the IOMAD-related sections that used to live in `spikes/phase0/FINDINGS.md` (written 2026-11-18 by a separate session), moved here **verbatim** on 2026-11-19 so that the active FINDINGS.md covers Exercism only. Nothing below was edited; the original line ranges are listed so the move can be audited. The two full IOMAD reports in this folder are separate documents:
`IOMAD_COMPLETE_MODULE_FEATURE_CAPABILITY_INVESTIGATION.md` and `LMS_AH_REQUIRED_MODULES_AND_FEATURE_SELECTION.md`.

## Reviewer notes added at archive time (please read before relying on anything below)

1. **Evidence files no longer exist.** The IOMAD containers, volumes, scripts and outputs cited below (`scripts/iomad_api_spike.output.txt`, `scripts/iomad_advanced_api_spike.py`, `ws_add_functions.php`, `task-595.log`, `src/iomad`, `externallib.php` line numbers) were deleted in the cleanup tasks of 2026-11-19. Claims tagged `[PROVEN]`/`[DOCUMENTED]` can no longer be re-checked locally; line numbers could not be re-verified.
2. **Possible contradiction on service functions.** Below, the built-in IOMAD service is said to contain "16" functions, and 26 more were injected. During Phase 0 runs recorded in the same session, the service showed 26 registered functions before additions and 38 exposed after adding core functions. The numbers do not agree; treat "16", "26 additional" and "42" as unreliable.
3. **"Status: COMPLETE" and "all containers preserved intact" are outdated.** The containers and volumes were removed on 2026-11-19.
4. **Unsupported figures.** Section 9.3 and 9.4 (RAM figures such as "16-32 GB" for Open edX, "Clean Native Tables (~12)", effort estimates of "6-8 / 8-10 / 12-14 person-weeks", "IOMAD lags upstream 3 to 9 months", tenant-isolation ratings for Canvas) have no supporting measurement or source in the repository. They are ASSUMPTIONS, not findings. Canvas and Open edX were not installed or tested.
5. **Non-admin isolation is INCONCLUSIVE** (stated in the text), yet section 9 calls the multi-tenancy flaw an "Architectural Flaw ... NO fix" and "PERMANENT NO-GO". The inconclusive test does not by itself prove that conclusion; the source-reading arguments (system-context capability checks) were not re-verified.
6. **Section 7.2 (PostgreSQL RLS realities) is generic and not IOMAD-specific**; it was moved here only to keep the active file Exercism-only. LMS-AH already implements forced RLS (see `CLAUDE.md`).
7. **Exercism and Piston content inside this archive (including the appendix at the end)** (the original header table, the decision matrix and section 8.2 diagram) is superseded by the active `FINDINGS.md`, which carries the corrected evidence statements.

Original line ranges moved from FINDINGS.md (IOMAD content): 1-40 (header, evidence tags, executive summary), 42-131 (sections 2-4), 223-236 (7.2 RLS), 252-301 (section 8 matrix and options A-C), 303-381 (8.2-8.4), 383-670 (section 9).

---

## [Original lines 1-40]
# Phase 0: IOMAD + Exercism + Piston Integration Feasibility & Final Architecture Recommendation

**Project**: AgnoHire Institution LMS (LMS-AH)  
**Location**: `D:\LMS-AH\spikes\phase0\`  
**Date**: November 18, 2026  
**Status**: COMPLETE (Phase 0 Feasibility & Research Finalized; Architectural Direction Defined; Phase 1 Implementation NOT Approved / Pending Formal Kickoff)  
**Evidence Tags**:
- `[PROVEN]`: Verified and demonstrated empirically via runnable spike code, container logs, and API payloads in `spikes/phase0/`.
- `[PARTIALLY PROVEN]`: Partial empirical demonstration requiring further qualification or having unresolved edge cases.
- `[INCONCLUSIVE]`: Empirical test yielded ambiguous or indistinguishable results (e.g., negative test indistinguishable from blanket permission denial).
- `[DOCUMENTED]`: Verified via official vendor documentation, repository source code, or published licenses.
- `[ASSUMPTION]`: Inferred engineering hypothesis or unverified projection.
- `[NOT TESTED]`: Out-of-scope or deliberately excluded from empirical testing.

---

## 1. Executive Summary & Overview

Phase 0 investigated the technical feasibility, architectural viability, licensing implications, and operational risks of integrating third-party components into the **AgnoHire Institution LMS (LMS-AH)** platform.

### Objectives Evaluated
1. **IOMAD (Moodle 5.1.9 multi-tenant fork)**: Evaluated as a backend learning management engine to handle institutional hierarchy, courses, enrolments, completion tracking, and grading.
2. **Exercism**: Evaluated for curriculum content, automated programming exercise evaluation, and track runner integration.
3. **Piston**: Evaluated as an alternative general-purpose code execution engine.

### High-Level Summary of Findings
| Component | Feasibility | Primary Strengths | Critical Bottlenecks & Risks | Recommended Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **IOMAD** | **Low / Problematic** | Mature course features, built-in hierarchical company management. | 562 database tables, PHP 8.3/Apache stack, brittle REST API requiring manual function injection, known API schema bugs, dual database architectures, poor headless support, heavy session/iframe impedance. Non-admin REST isolation test inconclusive. | **NO-GO** |
| **Exercism Content** | **High** | High-quality structured curriculum, concept exercises, comprehensive test suites. MIT licensed for curriculum repositories (`exercism-python`). | Unsupported self-hosted platform; no public API for track synchronization; requires custom runner ingestion. | **GO (Content Only)** |
| **Exercism Test Runner** | **Medium** | Turnkey grading; returns rich v3 JSON test reports (assertions, diffs, timing); runs offline with `--network none`. | AGPL-3.0 copyleft license; containerization does not automatically eliminate AGPL obligations. Requires legal review. | **CONDITIONAL GO** (Isolated runner execution; pending legal review) |
| **Piston** | **Low for Grading / High Overhead** | Lightweight REST API (`/api/v2/execute`), MIT license, multi-language support. | Requires `--privileged` container & cgroup v2 subtree setup; zero pre-installed runtimes in base image; failed package fetch in offline setup; provides no test assertions, grading logic, or curriculum. | **NO-GO** (For tested grading environment & model) |

### Definitive Recommendation: Option C (LMS-AH Native Architecture)
We recommend **Option C: Native LMS-AH Learning Architecture + Sandboxed Ephemeral Coding Engine**. LMS-AH must remain the sole system of record, utilizing its existing FastAPI + React + PostgreSQL Row-Level Security (RLS) multitenant core. Incorporating IOMAD introduces severe technical debt, operational overhead, and dual-database reconciliation risks. 

> [!IMPORTANT]
> **Architectural Approval vs. Implementation Approval**: Option C is approved as the **target architectural direction** for research and design purposes. This does **not** constitute approval to begin Phase 1 production implementation. Formal implementation requires separate scoping, design reviews, and authorized kickoff.

---

## [Original lines 42-131]
## 2. IOMAD Technical Feasibility & Assessment

### 2.1 Installation and Stack Footprint `[PROVEN]`
- **Container Environment**: Installed inside Docker on `postgres:16-alpine` and `moodlehq/moodle-php-apache:8.3`.
- **Database Schema**: Generates **562 database tables** in PostgreSQL (prefixed with `mdl_`).
- **Disk & Runtime Footprint**: Requires a dedicated Apache/PHP 8.3 container and persistent storage for `moodledata` (1.2+ GB base installation).
- **Startup & Performance**: Cold start on Windows bind mounts takes approximately 45–60 minutes for schema initialization and initial database population.
- **Web Interface**: `http://localhost:8090/login/index.php` responds with HTTP 200 OK (`Moodle 5.1.9 (Build 20261112)`).

```
+-----------------------------------------------------------------------+
| IOMAD Footprint Summary                                              |
+-----------------------------------------------------------------------+
| Tables: 562 tables (PostgreSQL 16)                                    |
| Runtime: PHP 8.3 + Apache MPM Prefork                                 |
| Database Prefix: mdl_ and mdl_local_iomad_*                           |
| Web Services: Disabled by default; REST protocol disabled by default  |
+-----------------------------------------------------------------------+
```

### 2.2 Functional Capabilities `[PROVEN]`
- **Hierarchical Company Structure**: Multi-tenancy is modeled through `local_iomad_companies` and `local_iomad_company_users`.
- **Course Assignment**: Courses are scoped to individual companies via `local_iomad_courses`.
- **Enrolment Lifecycle**: Handled via `block_iomad_company_admin_enrol_users`, supporting immediate user enrolment, suspension (`suspend=1`), and reinstatement (`suspend=0`).
- **Completion Tracking**: Supported via Moodle core completion criteria (e.g., self-completion, activity completion).
- **Gradebook**: Grade items and raw grades can be populated and retrieved via Moodle core gradebook functions.

---

## 3. IOMAD API and Multi-Tenant Isolation

### 3.1 Web Services API Configuration & Flaws `[PROVEN]`
- **Default External Service Deficiency**: The built-in IOMAD external service (`iomadservice`, ID 2) contains only 16 specific IOMAD functions. Standard Moodle operations—including user creation (`core_user_create_users`), course creation (`core_course_create_courses`), completion retrieval (`core_completion_get_course_completion_status`), and gradebook queries (`gradereport_user_get_grade_items`)—fail with `accessexception` unless manually bound to the service via custom PHP scripts (`ws_add_functions.php`).
- **Company Creation API Bug**: Calling `block_iomad_company_admin_create_companies` creates the database record but consistently fails to return a valid schema, throwing `invalid_response_exception` on initial invocation and `invalid_parameter_exception` on duplicate shortnames. Any programmatic integration must perform an out-of-band lookup by company shortname.
- **Host Header Sensitivity**: Moodle strictly enforces that the HTTP `Host` header exactly matches the configured `$CFG->wwwroot`. Mismatched proxy headers result in immediate HTTP 303 redirects, requiring strict reverse proxy alignment.

### 3.2 Multi-Tenant Isolation Testing: Detailed Investigation `[PARTIALLY PROVEN]` & `[INCONCLUSIVE]`

An empirical multi-tenant isolation experiment was executed using Company Manager accounts (`scripts/iomad_advanced_api_spike.py`):
- **Company 1**: Spike University A (`spka1`, Manager: `spike.manager.a`, ID: 5, Role: `companymanager` / 10)
- **Company 2**: Spike University B (`spkb1`, Manager: `spike.manager.b`, ID: 6, Role: `companymanager` / 10)

```
+--------------------------------------------------------------------------------------------+
| Multi-Tenant API Execution Matrix (Manager A Token)                                       |
+--------------------------------------------------------------------------------------------+
| Call Description                                 | Target Tenant | Result Returned         |
+--------------------------------------------------+---------------+-------------------------+
| Positive Test: Query Own Company Courses (Co 1)  | Company 1     | Access Control Exception|
| Negative Test: Query Cross-Company Courses (Co 2)| Company 2     | Access Control Exception|
| Positive Test: Query Own Dept Users (Dept 1)     | Company 1     | Access Control Exception|
| Negative Test: Query Cross-Dept Users (Dept 2)   | Company 2     | Access Control Exception|
| Negative Test: Enrol Cross-Company User (User 4) | Company 2     | Access Control Exception|
| Negative Test: Query Cross-Company Grades (User 4)| Company 2    | Access Control Exception|
| Negative Test: Manager B Queries Co 1 Courses    | Company 1     | Access Control Exception|
+--------------------------------------------------------------------------------------------+
```

#### Detailed Root Cause Investigation of Access Exceptions:
1. **Blanket Web Service Failure (Positive Control Failed)**:
   In the test runs, Manager A's calls to retrieve **its own company courses and users** also failed with `webservice_access_exception` (`errorcode: accessexception`).
   - *Investigation Finding*: In Moodle/IOMAD, the `companymanager` role does not inherit web service execution capabilities (`webservice/rest:use` or context-level function authorization) by default. The tokens generated for Manager A and Manager B were rejected at the global web service gateway before reaching IOMAD company scoping logic.
2. **Distinguishing Legitimate Access vs. Cross-Company Denial**:
   - Because the positive access control test (Manager A accessing Company A) failed, the failure of the negative test (Manager A accessing Company B) **cannot be treated as proof of tenant isolation**. Both failed due to the identical blanket permission denial.
   - Therefore, non-admin token-level tenant isolation is classified as **`[INCONCLUSIVE]`**.
3. **Admin-Scoped Company Filtering `[PROVEN]`**:
   When using the **Admin token** with company scoping parameters (`scripts/iomad_api_spike.py`), `block_iomad_company_admin_get_company_courses` returned Course 2 for Company 1 and returned empty `[]` for Company 2. This proves that company ID filtering functions exist at the query layer when invoked by authorized roles.
4. **Application-Level Filtering, Not Database RLS**:
   IOMAD's tenant separation is implemented entirely within PHP SQL queries (joining `mdl_local_iomad_*` tables). The underlying PostgreSQL database does not enforce tenant isolation.

---

## 4. SSO and Iframe Integration Architecture

### 4.1 Iframe Embedding Constraints `[PROVEN]` & `[DOCUMENTED]`
- **Default Headers**: IOMAD serves `X-Frame-Options: sameorigin` and disables embedding (`$CFG->allowframeembedding = 0`).
- **Embedding Requirements**:
  1. Set `$CFG->allowframeembedding = 1` in `config.php`.
  2. Configure Content-Security-Policy (CSP) headers: `frame-ancestors 'self' https://<lms-ah-domain>`.
  3. Configure PHP session cookies with `SameSite=None; Secure`. In cross-origin iframe scenarios, modern browsers (Chrome, Safari, Edge) block cookies without `SameSite=None; Secure`, terminating active sessions.
- **User Experience Drawback**: Embedding IOMAD inside a React/shadcn LMS shell produces an inconsistent "double-header / double-navigation" visual experience, slow responsive rendering, and inconsistent mobile viewport behavior.

### 4.2 SSO Mechanisms `[DOCUMENTED]`
- **Available Plugins**: The IOMAD code tree includes `auth_iomadoidc` (OpenID Connect), `auth_iomadsaml2` (SAML 2.0), `auth_oauth2`, and `auth_lti`.
- **Integration Topology**:
  - LMS-AH would need to act as an OpenID Connect Identity Provider (IdP) or connect both systems to an external provider (Keycloak, Auth0, Okta).
  - A user authenticating in LMS-AH would receive an authorization code, which IOMAD exchanges for an ID token via back-channel communication.
- **Architectural Debt**: Implementing and maintaining a custom OIDC IdP in LMS-AH solely to authenticate users into an internal IOMAD iframe introduces significant architectural complexity: dual session invalidation, dual logout handling, role synchronization latency, and token refresh synchronization.

---

## [Original lines 223-236]
### 7.2 PostgreSQL Row-Level Security (RLS) Realities `[DOCUMENTED]`
RLS provides powerful relational policy enforcement at the SQL query planner level, but it is **not** cryptographic isolation. For RLS to provide reliable multi-tenant isolation, the following constraints must be met:
1. **Superuser & BYPASSRLS Risks**:
   - PostgreSQL `SUPERUSER` accounts and any role possessing the `BYPASSRLS` attribute completely bypass RLS policies. Application connection pools must **never** connect as a superuser or role with `BYPASSRLS`.
2. **Table Owner Bypass & Forced RLS**:
   - By default, the owner of a table (`TABLEOWNER`) bypasses RLS policies on that table.
   - **Requirement**: In production, all tenant-isolated tables must execute:
     ```sql
     ALTER TABLE <table_name> ENABLE ROW LEVEL SECURITY;
     ALTER TABLE <table_name> FORCE ROW LEVEL SECURITY;
     ```
     `FORCE ROW LEVEL SECURITY` ensures that RLS policies apply even to the table owner.
3. **Application Role Separation**:
   - Dedicated, unprivileged application roles (`lms_app_user`) must be used for runtime queries, setting `app.current_tenant_id` on each checkout from the connection pool. Database migrations must run under a separate administrative role.

## [Original lines 252-301]
## 8. Final Architecture Recommendation and GO/NO-GO Decisions

```
+-------------------------------------------------------------------------------------------------+
| Integration Decision Matrix                                                                     |
+-------------------------------------------------------------------------------------------------+
| Evaluation Target          | Recommendation | Primary Justification                             |
+----------------------------+----------------+---------------------------------------------------+
| IOMAD as LMS Engine        | NO-GO          | 562 tables; dual DB; fragile REST; unverified     |
|                            |                | non-admin isolation; poor headless/iframe fit.    |
| Exercism Hosted Platform   | NO-GO          | Unsupported for private hosting; no sync APIs.    |
| Exercism Curriculum Tracks | GO             | High quality; MIT license; easily ingested.       |
| Exercism Test Runners      | CONDITIONAL GO | Fast, structured grading; run as ephemeral        |
|                            |                | sandboxes; requires legal review for AGPL-3.0.    |
| Piston Execution Engine    | NO-GO          | Requires privileged container; lacks grading,     |
|                            |                | assertions, and curriculum; package setup burden. |
+-------------------------------------------------------------------------------------------------+
```

### 8.1 Evaluated Architecture Options

#### Option A: Full IOMAD Integration (IOMAD as LMS Engine + LMS-AH as Identity Shell)
- **Concept**: LMS-AH handles authentication and proxies/iframes IOMAD. IOMAD handles all courses, enrolments, completions, and grading.
- **Verdict**: **NO-GO**.
- **Reasoning**:
  - Requires maintaining two massive monolithic web stacks (FastAPI + React AND PHP 8.3 + Apache).
  - Forces users into an unbranded, inconsistent iframe UI.
  - Requires complex OIDC identity provider bridging and dual-session synchronization.
  - Database schema redundancy: 562 Moodle tables running alongside the LMS-AH PostgreSQL database.

#### Option B: Headless IOMAD (IOMAD as Headless Backend via REST)
- **Concept**: The LMS-AH React frontend interacts exclusively with IOMAD's REST web services.
- **Verdict**: **NO-GO**.
- **Reasoning**:
  - Moodle/IOMAD is inherently server-rendered and not designed as a headless API engine.
  - Core functions must be manually enabled via custom PHP scripts; REST APIs lack essential endpoints.
  - Known API schema errors on fundamental operations (e.g., `create_companies`).
  - No real-time webhook infrastructure without custom PHP Moodle event plugin development.

#### Option C: Native LMS-AH Learning Architecture + Sandboxed Ephemeral Coding Engine (RECOMMENDED)
- **Concept**:
  - LMS-AH implements native learning modules (courses, modules, lessons, completions, gradebook) directly within its FastAPI + PostgreSQL (RLS) + React architecture.
  - Exercism's MIT-licensed coding curriculum is ingested into LMS-AH native course structures.
  - Automated code evaluation is handled by an asynchronous worker queue (ARQ + Redis) dispatching short-lived, ephemeral Docker runner containers with `--network none`.
- **Verdict**: **GO (Target Architecture Direction Approved for Planning; Implementation Pending Separate Kickoff)**.
- **Reasoning**:
  - **Zero Database Bloat**: Preserves clean, high-performance PostgreSQL schema with native RLS multitenancy.
  - **Unified User Experience**: Pure React + TypeScript + shadcn/ui frontend with no jarring iframe transitions.
  - **Operational Simplicity**: Standard Docker Compose stack (FastAPI, React, PostgreSQL, Redis, ARQ). No PHP/Apache containers to maintain.
  - **Strict Security**: Student code runs in isolated, network-disabled ephemeral containers without requiring host-privileged containers.

## [Original lines 303-381]
---

### 8.2 Recommended Target System Architecture (Option C)

```mermaid
flowchart TD
    subgraph ClientBrowser [Browser / Client Tier]
        ReactUI["LMS-AH Frontend (React + TypeScript + shadcn)"]
    end

    subgraph GatewayTier [Reverse Proxy Tier]
        Caddy["Caddy Reverse Proxy (TLS Termination / HTTPS)"]
    end

    subgraph AppTier [Application Tier]
        FastAPI["LMS-AH API (FastAPI / Python 3.12)"]
        ARQWorker["Asynchronous Evaluation Worker (ARQ)"]
    end

    subgraph DataTier [Persistence & Messaging Tier]
        PostgreSQL[("PostgreSQL 16 (Multi-Tenant with Forced RLS)")]
        Redis[("Redis 7 (Cache & Task Queue)")]
    end

    subgraph SandboxTier [Isolated Evaluation Sandbox]
        DockerDaemon["Isolated Execution Daemon (Dedicated Socket / gVisor)"]
        Runner1["Ephemeral Test Runner (Python / pytest, --network none)"]
        Runner2["Ephemeral Test Runner (JS / Jest, --network none)"]
    end

    subgraph CurriculumSource [Content Assets]
        MITCurriculum["MIT Track Curricula (Exercism / Custom Ingestion)"]
    end

    ReactUI -->|HTTPS / WSS| Caddy
    Caddy -->|/api/*| FastAPI
    Caddy -->|/*| ReactUI
    FastAPI -->|Tenant-Scoped Queries| PostgreSQL
    FastAPI -->|Enqueue Grading Jobs| Redis
    Redis -->|Dequeue Jobs| ARQWorker
    ARQWorker -->|Spin up ephemeral container| DockerDaemon
    DockerDaemon -->|--network none, --read-only, --cap-drop=ALL| Runner1
    DockerDaemon -->|--network none, --read-only, --cap-drop=ALL| Runner2
    Runner1 -->|results.json (v3)| ARQWorker
    ARQWorker -->|Record Grade & Feedback| PostgreSQL
    FastAPI -.->|Ingest Exercises| MITCurriculum
```

---

### 8.3 Native LMS Modules LMS-AH Must Develop

Because IOMAD is rejected, LMS-AH must natively develop the following functional learning modules within its FastAPI/React architecture:

1. **Course & Curriculum Hierarchy**:
   - Data models and management for Programs, Courses, Modules, Lessons, and Coding Exercises.
   - Prerequisite tracking, unlock rules, and sequencing logic.
2. **Curriculum Ingestion Pipeline**:
   - Automated parser to ingest MIT-licensed exercise repositories (markdown instructions, test files, starter code) into native database entities.
3. **Enrolment & Cohort Management**:
   - Institutional class rosters, student course registrations, faculty course assignments, and cohort-based access control scoped by institution tenant ID.
4. **Student Progression & Completion Tracking**:
   - Granular tracking of lesson views, exercise submissions, completion timestamps, and certificate/completion status.
5. **Interactive Coding & Evaluation Interface**:
   - Student web IDE (Monaco Editor) with real-time test execution status, syntax highlighting, and structured test report visualization.
6. **Gradebook, Rubrics & Transcripts**:
   - Automated grade calculations, assignment weights, instructor grade override workflows, and exportable student transcripts.
7. **Institutional Audit Trails**:
   - Secure logging of enrolment changes, grading history, and submission records protected by database-level policies.

---

### 8.4 Scope Boundary & Next Actions

- **Phase 0 Status**: Formal research, feasibility analysis, empirical spikes, and architectural definition are **CONCLUDED**.
- **Preservation Notice**: All containers, volumes, experiment scripts, and output files under `spikes/phase0/` remain preserved intact. No infrastructure has been torn down or altered.
- **Phase 1 Boundary**: No production application development or database migrations have commenced. Phase 1 requires formal user sign-off and requirement prioritization.

---

## [Original lines 383-670]
## 9. Root Cause Analysis and Alternative Solutions

Following team feedback and technical leadership review, this section provides an in-depth code-level investigation into the 7 critical IOMAD failures identified in Phase 0, assesses practical mitigation patterns, benchmarks external LMS platforms, and establishes a definitive comparative decision framework.

### 9.1 In-Depth Root Cause Analysis of Identified IOMAD Issues

```
+---------------------------------------------------------------------------------------------------------------------------+
| IOMAD Core Issue Matrix                                                                                                  |
+------------------------------------------+-----------------------+-----------------------------+--------------------------+
| Issue Description                        | Classification        | Root Cause File / Location  | Fixable Without Core Mod?|
+------------------------------------------+-----------------------+-----------------------------+--------------------------+
| 1. Missing Web Service Functions         | Known Limitation      | db/services.php             | YES (Via script/plugin)  |
| 2. Company Creation Schema Error         | Code Defect (Bug)     | externallib.php:223-263     | PARTIAL (Workaround only)|
| 3. Company Manager Permission Failure    | Architectural Flaw    | externallib.php (System Ctx)| NO (Cannot scope token)  |
| 4. Multi-Tenant API Scoping Flaw         | Architectural Flaw    | externallib.php:913-925     | NO (Bypasses caller org) |
| 5. SSO & Iframe Embedding Restrictions   | Configuration/Security| Moodle Session/Cookie Engine| YES (High dev effort)    |
| 6. Monolithic Database Complexity        | Architectural Design  | PostgreSQL Schema (562 tbls)| NO (Inherent to Moodle)  |
| 7. Integration & Maintenance Overhead    | Operational Risk      | Upstream Moodle/PHP Lifecycle| NO (Perpetual debt)      |
+------------------------------------------+-----------------------+-----------------------------+--------------------------+
```

#### Issue 1: IOMAD REST API Limitations and Missing Service Functions
- **Exact Root Cause**:
  In `public/blocks/iomad_company_admin/db/services.php`, the built-in external service `iomadservice` declares only 16 specific IOMAD functions. Standard Moodle capabilities—including user provisioning (`core_user_create_users`), course creation (`core_course_create_courses`), course category allocation, completion status retrieval (`core_completion_get_course_completion_status`), user grades (`gradereport_user_get_grade_items`), and user suspension (`block_iomad_company_admin_suspend_user`)—are omitted from the service declaration.
- **Empirical Evidence**:
  Calls to standard Moodle endpoints failed with `webservice_access_exception` (`Access control exception`) until `scripts/ws_add_functions.php` explicitly injected 26 additional functions into `mdl_external_services_functions` (`[PROVEN]`).
- **Classification**: **Known Service Definition Limitation**.
- **Fixability Without Core Modification**: **YES**. An external service can be extended via Moodle database scripts or packaged as a standalone local plugin (`local_lmsah_service`) defining a comprehensive service manifest in `db/services.php`.

#### Issue 2: Company Creation API Response Schema Error
- **Exact Root Cause**:
  In `public/blocks/iomad_company_admin/externallib.php`, the method `create_companies_returns()` (lines 223–266) declares 34 return fields. Optional fields—such as `custom1`, `custom2`, `custom3`, `customcss`, `maincolor`, `headingcolor`, and `linkcolor`—are defined as:
  ```php
  'custom1' => new external_value(PARAM_TEXT, 'Company custom 1'),
  'maincolor' => new external_value(PARAM_TEXT, 'Company main color'),
  ```
  Crucially, they omit the `VALUE_OPTIONAL` flag. When `create_companies()` inserts a new company and retrieves it via `$newcompany = $DB->get_record('local_iomad_companies', ['id' => $companyid])` (line 189), these columns default to SQL `NULL`. During response validation, Moodle's `external_api::clean_returnvalue()` encounters `null` for a mandatory `PARAM_TEXT` field and throws an `invalid_response_exception`. Because the database write commits at line 163 *before* return schema validation, subsequent retries fail with `invalid_parameter_exception` ("Company shortname is already being used", line 151).
- **Empirical Evidence**:
  Verified in `scripts/iomad_api_spike.output.txt` lines 18–35 (`[PROVEN]`) and confirmed by source analysis of `externallib.php` lines 145–266 (`[DOCUMENTED]`).
- **Classification**: **Code Defect (IOMAD Core Web Service Bug)**.
- **Fixability Without Core Modification**: **PARTIALLY**.
  1. *Client Workaround*: The caller can pass empty strings (`""`) for all optional parameters in the input payload, though some columns default to null internally.
  2. *Defensive Recovery*: The caller must intercept `invalid_response_exception` and immediately query `get_companies` by shortname to retrieve the created record.
  3. *Custom Wrapper*: A custom plugin (`local_lmsah_bridge`) can expose a sanitised endpoint wrapping the insertion logic with a properly validated return structure.

#### Issue 3: Company Manager Web-Service Permission Failure
- **Exact Root Cause**:
  Two compounding defects prevent non-admin company managers from using IOMAD's REST API:
  1. Role permissions: The default `companymanager` role (role ID 10) in `mdl_role_capabilities` has zero web service capabilities (`webservice/rest:use` is missing).
  2. Hardcoded System Context enforcement: In `externallib.php`, every administrative function explicitly checks capabilities against `context_system::instance()`:
     ```php
     // Line 902-904 in externallib.php
     $context = context_system::instance();
     self::validate_context($context);
     require_capability('block/iomad_company_admin:viewcourses', $context);
     ```
     In Moodle's permission hierarchy, Company Managers are assigned their role within specific **Company Category Contexts** or Department Contexts, **never** at the System Context (`context_system`). Consequently, Moodle immediately halts execution with an `accessexception`.
- **Empirical Evidence**:
  Verified in `scripts/iomad_advanced_api_spike.py` (`task-595.log` lines 150–216): all API calls performed with Manager A's token were rejected at the global authentication gateway with `webservice_access_exception` (`[PROVEN]`).
- **Classification**: **Architectural Flaw (Monolithic System-Context Assumption)**.
- **Fixability Without Core Modification**: **NO**.
  Granting `companymanager` system-level capabilities violates tenant security across the entire Moodle instance. Company managers cannot be safely issued direct REST API tokens under IOMAD's native codebase.

#### Issue 4: Multi-Tenant Isolation and Authorization Flaws in REST APIs
- **Exact Root Cause**:
  In `public/blocks/iomad_company_admin/externallib.php` (lines 913–925):
  ```php
  if (!empty($params['companyid'])) {
      $companies = $DB->get_records('local_iomad_companies', ['id' => $params['companyid']]);
  } else {
      $companies = $DB->get_records('local_iomad_companies', ['suspended' => 0]);
  }
  ```
  The API function `get_company_courses` (and similarly `get_departments` and `get_department_users`) takes `$params['companyid']` as an unvalidated user argument. It **never cross-references the caller's identity (`$USER->id`) against `local_iomad_company_users`**. If an integration account possesses system capabilities, passing `companyid=2` returns Company 2 data; omitting `companyid` dumps data for **all companies in the database**.
- **Empirical Evidence**:
  Admin token queries returned Company 1 courses when `companyid=1` was supplied, and returned an empty list when `companyid=2` was supplied. The API function does not infer or restrict tenant context from the caller token (`[PROVEN]`).
- **Classification**: **Architectural Limitation (System-to-System Master Service Design)**.
- **Fixability Without Core Modification**: **NO**.
  IOMAD's API is fundamentally designed as a single-tenant administrative backdoor for external billing scripts, not a multi-tenant client API. All tenant isolation logic must be externally implemented and enforced by the LMS-AH FastAPI middleware before relaying queries via an Admin master token.

#### Issue 5: SSO and Iframe Embedding Restrictions
- **Exact Root Cause**:
  1. *Clickjacking & Framing*: Moodle defaults to `$CFG->allowframeembedding = 0` and emits `X-Frame-Options: sameorigin`.
  2. *Cookie Partitioning (CHIPS)*: Modern browsers (Chrome 115+, Safari ITP, Firefox Enhanced Tracking Protection) block or partition unpartitioned third-party cookies in iframes. Moodle's `MoodleSession` cookie requires `SameSite=None; Secure` to operate in cross-site embedded contexts, which introduces CSRF exposure unless explicitly mitigated by CSP `frame-ancestors`.
  3. *OIDC Dual-Session Overhead*: The bundled `auth_iomadoidc` plugin requires setting up an OpenID Connect Provider in LMS-AH (FastAPI). Synchronizing login, session duration, role promotion, and immediate single logout (SLO) across an iframe boundary requires back-channel logout hooks and token refresh coordination.
- **Empirical Evidence**:
  Inspected `config.php` and HTTP response headers on `http://localhost:8090/login/index.php`: `X-Frame-Options: sameorigin` served by default (`[PROVEN]`).
- **Classification**: **Security Hardening & Cross-Origin Protocol Impedance**.
- **Fixability Without Core Modification**: **YES (High Engineering Overhead)**. Requires configuring `$CFG->allowframeembedding = 1`, custom CSP headers, reverse-proxy cookie rewriting, and building an OAuth2/OIDC server in LMS-AH.

#### Issue 6: Moodle/IOMAD Database and Architectural Complexity
- **Exact Root Cause**:
  IOMAD inherits Moodle's 20-year-old monolithic architecture:
  - Generates **562 database tables** in PostgreSQL upon installation.
  - Relies on PHP serialized blobs in configuration tables (`mdl_config_plugins`).
  - Utilizes polymorphic ID references without relational foreign keys across plugins.
  - Implements multi-tenancy as a loose set of custom tables (`mdl_local_iomad_*`) joined at runtime by PHP queries, rather than leveraging modern database-level constraints or Row-Level Security (RLS).
- **Empirical Evidence**:
  PostgreSQL database inspection confirmed 562 tables created in schema `public` (`[PROVEN]`).
- **Classification**: **Inherent Monolithic Architecture**.
- **Fixability Without Core Modification**: **NO**. The relational sprawl cannot be simplified or decoupled.

#### Issue 7: Integration and Maintenance Overhead
- **Exact Root Cause**:
  - *Technology Stack Divergence*: AgnoHire LMS is built on Python 3.12, FastAPI, SQLAlchemy, Redis, and React 18. Maintaining IOMAD introduces PHP 8.3, Apache, Composer, Moodle cron daemons, and separate PostgreSQL connection pools.
  - *Upstream Dependency Lag*: IOMAD is an open-source downstream fork of Moodle maintained by a third-party consultancy (E-Learn Design). Upstream Moodle releases quarterly security updates and annual major versions. IOMAD historically lags upstream releases by 3 to 9 months, creating security patch backlogs and compatibility risks when attempting upstream upgrades.
- **Empirical Evidence**:
  Examined `UPGRADING.md` and repository commit patterns in `src/iomad` (`[DOCUMENTED]`).
- **Classification**: **Long-Term Operational & Governance Risk**.
- **Fixability Without Core Modification**: **NO**.

---

### 9.2 Evaluation of Potential Solutions

```mermaid
flowchart TD
    subgraph SolutionPatterns [Evaluated Integration Patterns]
        S1["Pattern 1: Centralized Master Admin Gateway"]
        S2["Pattern 2: Custom Bridge Plugin (local_lmsah)"]
        S3["Pattern 3: Hybrid REST + OIDC SSO"]
        S4["Pattern 4: Pure Native LMS in LMS-AH"]
    end

    S1 -->|High Risk| Risk1["Single Admin Token compromise leaks all tenants"]
    S2 -->|High Effort| Risk2["PHP Plugin maintenance across Moodle upgrades"]
    S3 -->|Brittle UX| Risk3["Cross-site cookie phaseout breaks iframe sessions"]
    S4 -->|Clean Arch| Benefit["Single DB, RLS tenant safety, 100% React UX"]
```

#### Solution 1: Centralized Master Service Account Pattern
- **Description**: Configure a single dedicated System Administrator service account in IOMAD. LMS-AH stores this Master Token securely. All requests from LMS-AH (students, managers, faculty) flow through LMS-AH's FastAPI backend, which strictly enforces institution tenant ID boundaries before executing scoped IOMAD API calls using the Master Token.
- **Implementation Effort**: **Medium** (2–3 weeks to build the FastAPI proxy abstraction and error interceptors).
- **Technical Risks**:
  - *Critical Security Risk*: A flaw or vulnerability in LMS-AH proxy logic allows accidental cross-tenant data exposure because the IOMAD master token has full, unrestricted access to all 562 tables and all companies.
  - *Company Creation Bug*: LMS-AH must implement defensive workarounds for `create_companies` schema failures.

#### Solution 2: Custom IOMAD Integration Plugin (`local_lmsah_bridge`)
- **Description**: Develop a custom PHP Moodle plugin (`local_lmsah_bridge`) installed into IOMAD. This plugin registers a dedicated external service that:
  - Validates caller tenant context against `$USER->companyid`.
  - Fixes schema bugs in `create_companies` by returning a clean, validated JSON structure.
  - Implements event observers to dispatch webhooks back to LMS-AH on course completion or grade events.
- **Implementation Effort**: **High** (4–6 weeks of specialized PHP/Moodle development, unit testing, and Docker packaging).
- **Technical Risks**:
  - Introduces custom PHP codebase that must be maintained, tested, and upgraded across every future IOMAD/Moodle release.
  - Requires PHP/Moodle domain expertise within a team primarily specialized in Python/FastAPI and React/TypeScript.

#### Solution 3: Standard Moodle REST APIs Alongside IOMAD
- **Description**: Use standard Moodle functions (`core_user_*`, `core_course_*`, `gradereport_*`) for learning operations and reserve IOMAD APIs exclusively for company provisioning.
- **Implementation Effort**: **Low to Medium** (1–2 weeks to register functions via `ws_add_functions.php`).
- **Technical Risks**:
  - *Catastrophic Isolation Leak*: Standard Moodle functions are completely unaware of IOMAD company scoping. For example, calling `core_user_get_users` returns all users across all institutions in the database! Developers must ensure no standard Moodle call is made without manual company filtering.

#### Solution 4: Secure OIDC SSO + Iframe Integration
- **Description**: Implement an OpenID Connect server in LMS-AH. When a user navigates to the LMS view, LMS-AH renders an `<iframe>` pointing to IOMAD. IOMAD authenticates the user silently via `auth_iomadoidc`.
- **Implementation Effort**: **High** (4–5 weeks for OIDC IdP implementation, CSP tuning, and iframe lifecycle handling).
- **Technical Risks**:
  - *Browser Cookie Deprecation*: Safari ITP and Google Chrome Privacy Sandbox actively restrict third-party iframe cookies. Unless CHIPS (`Partitioned` cookies) or the Storage Access API is supported and granted by the user, embedded IOMAD sessions will disconnect unexpectedly.
  - *Poor User Experience*: Nested scrollbars, conflicting navigation menus, and disparate theme styling.

---

### 9.3 Alternative LMS Platforms Benchmark

To thoroughly validate whether replacing IOMAD is the right decision, three major open-source learning management alternatives were evaluated against native development:

```
+-------------------------------------------------------------------------------------------------------------------+
| Comprehensive LMS Alternatives Comparison Matrix                                                                  |
+--------------------------+--------------------+--------------------+--------------------+-------------------------+
| Evaluation Criteria      | Moodle Core (v5.x) | Open edX (Tutor)   | Canvas LMS (OSS)   | LMS-AH Native LMS       |
+--------------------------+--------------------+--------------------+--------------------+-------------------------+
| Multi-Tenancy Model      | None (Categories)  | Site Organizations | Account Hierarchies| Native PostgreSQL RLS   |
| Tenant Isolation Level   | Soft (Application) | Soft (Application) | Medium (DB Scoped) | HARD (Engine-Level RLS) |
| Backend Architecture     | PHP 8.3 / Monolith | Django / Microserv.| Ruby on Rails      | Python 3.12 / FastAPI   |
| Database Sprawl          | 562 Tables         | MySQL+Mongo+Redis  | PostgreSQL (300+)  | Clean Native Tables (~12)|
| REST API Quality         | RPC-style / Legacy | Modern REST / MFEs | Modern REST / LTI  | Native OpenAPI / Pydantic|
| React Integration        | Iframe / Custom MFE| Micro-Frontends    | Iframe / API       | 100% Native Components  |
| Open Source License      | GPL-3.0            | AGPL-3.0           | AGPL-3.0           | Proprietary / Permissive|
| Minimum Idling RAM       | 1.5 GB             | 16 GB - 32 GB      | 6 GB - 8 GB        | < 500 MB                |
| Operational Complexity   | High               | Extreme            | High               | Low (Standard Compose)  |
| Coding Engine Fit        | External LTI only  | Custom XBlock only | External LTI only  | Native ARQ Worker Queue |
+--------------------------+--------------------+--------------------+--------------------+-------------------------+
```

#### Detailed Alternative Platform Analysis:
1. **Vanilla Moodle Core (without IOMAD)**:
   - *Pros*: Vast ecosystem, extensive assessment tools, upstream stability without fork lag.
   - *Cons*: **Zero native multi-tenancy**. Moodle Workplace (multi-tenant Moodle) is strictly commercial and proprietary. Emulating multi-tenancy in core Moodle via Course Categories and Cohorts lacks administrative separation, institutional branding, and secure delegation.
   - *Verdict*: **Unviable for multi-tenant SaaS**.
2. **Open edX**:
   - *Pros*: Designed for massive scale, excellent course authoring, modern React-based Micro-Frontends (MFEs).
   - *Cons*: Extreme operational burden. Requires 16–32 GB RAM, deploying over 15 distinct containerized services (Tutor, Django LMS, CMS, Discovery, MongoDB, MySQL, Elasticsearch, RabbitMQ, Redis). Customizing Open edX requires deep knowledge of Django and XBlocks.
   - *Verdict*: **Disproportionately heavy and operationally unviable**.
3. **Canvas LMS (Open Source Core)**:
   - *Pros*: Clean account/sub-account multi-tenant hierarchy, mature REST API, modern assignment workflow.
   - *Cons*: Heavy Ruby on Rails monolith requiring substantial background workers, Redis, and PostgreSQL instances. Deploying and maintaining Canvas OSS is notoriously complex compared to FastAPI. AGPL-3.0 license considerations apply to modifications.
   - *Verdict*: **High operational complexity without technical synergy**.
4. **Native LMS-AH Learning Architecture**:
   - *Pros*:
     - **Database Unity**: Extends the existing PostgreSQL database using existing Row-Level Security policies.
     - **Zero Cross-Tenant Leakage Risk**: Multi-tenancy is enforced directly by PostgreSQL relational policies on every query.
     - **Frontend Harmony**: Pure React 18 + TypeScript + shadcn/ui. Zero iframes, zero double headers.
     - **Unified Tech Stack**: 100% Python/FastAPI and React. No PHP, no Apache, no Ruby, no extra DBMS engines.
     - **Turnkey Coding Assessment**: Native integration with ARQ workers and sandboxed Docker runner containers.
   - *Cons*: Requires developing course management, progression, and gradebook modules natively.

---

### 9.4 Architectural Trade-Off Analysis: Three Paths Forward

```
+------------------------------------------------------------------------------------------------------------------------+
| Three Paths Strategic Comparison                                                                                      |
+--------------------------+----------------------------------+-----------------------------+----------------------------+
| Dimension                | Approach A: Fix & Integrate IOMAD| Approach B: Adopt Canvas OSS| Approach C: Native LMS-AH  |
+--------------------------+----------------------------------+-----------------------------+----------------------------+
| Initial Development Effort| 8 – 10 Person-Weeks             | 12 – 14 Person-Weeks        | 6 – 8 Person-Weeks         |
| Long-Term Maintenance    | VERY HIGH (Upstream PHP lag)     | HIGH (Rails monolith ops)   | VERY LOW (Unified codebase)|
| Multi-Tenant Security    | Fragile (Application proxying)   | Moderate (Sub-accounts)     | OPTIMAL (PostgreSQL RLS)   |
| UI / UX Cohesion         | Jarring (Iframe / Double Nav)    | Fragmented (Iframe / Redirect)| SEAMLESS (Pure React/Tailwind)|
| Infrastructure Footprint | Heavy (Apache + PHP + 562 tables)| Heavy (Rails + Redis + PG)  | MINIMAL (Shared FastAPI/PG)|
| Team Skillset Synergy    | Low (Requires PHP expertise)     | Low (Requires Ruby/Rails)   | 100% Match (Python / React)|
| Coding Sandbox Coupling  | Complex (Custom LTI / Webhooks)  | Complex (LTI Tool Provider) | Native (Internal ARQ Tasks)|
+--------------------------+----------------------------------+-----------------------------+----------------------------+
```

#### Detailed Breakdown of Approach A: Fix & Integrate Existing IOMAD
- **Scope of Work**:
  1. Build a custom wrapper service (`ws_add_functions.php` or `local_lmsah_bridge`) to register 42 core functions.
  2. Implement defensive API clients in FastAPI to handle `create_companies` schema failures.
  3. Implement Master Service Account proxy gateway in FastAPI to enforce tenant scoping.
  4. Build an OIDC Identity Provider in FastAPI to authenticate iframe sessions via `auth_iomadoidc`.
  5. Configure Caddy reverse proxy for cross-site cookie partitioning (`SameSite=None; Secure`) and CSP headers.
- **Estimated Effort**: **8–10 Person-Weeks**.
- **Fatal Flaw**: Even after investing 8–10 weeks of development, the platform remains burdened by a 562-table PHP monolith, dual-database reconciliation risks, and unavoidable iframe UI degradation.

#### Detailed Breakdown of Approach B: Replace IOMAD with Another External LMS (e.g., Canvas OSS)
- **Scope of Work**:
  1. Deploy and orchestrate Canvas LMS Ruby on Rails stack in Docker.
  2. Configure sub-account hierarchy for institutional multitenancy.
  3. Implement LTI 1.3 / Advantage integration to embed Canvas views into React.
  4. Synchronize user identities and course enrollments via Canvas REST API.
- **Estimated Effort**: **12–14 Person-Weeks**.
- **Fatal Flaw**: Introduces a second massive application stack (Ruby on Rails) with substantial hosting overhead (6+ GB RAM) and still requires iframe embedding or external redirects.

#### Detailed Breakdown of Approach C: Build LMS Functionality Natively in LMS-AH (RECOMMENDED)
- **Scope of Work**:
  1. Design and migrate ~12 native tables: `courses`, `modules`, `lessons`, `exercises`, `enrollments`, `progress`, `submissions`, `grades` with `FORCE ROW LEVEL SECURITY`.
  2. Build FastAPI REST endpoints for course authoring, student progression, and grading.
  3. Implement curriculum ingestion CLI/service to parse MIT-licensed exercise repositories into native lessons.
  4. Connect coding exercise submissions to ARQ asynchronous worker dispatching ephemeral Docker test runners.
  5. Build React UI components using existing shadcn/ui library: course player, curriculum tree, Monaco editor, and gradebook tables.
- **Estimated Effort**: **6–8 Person-Weeks**.
- **Key Advantage**: Produces a clean, high-performance, unified platform that requires zero extra hosting infrastructure, eliminates all dual-database failure modes, and matches the team's core technical competencies perfectly.

---

### 9.5 Final Technical Justification and TL-Ready Recommendation

```
+---------------------------------------------------------------------------------------------------+
| Final Strategic Decision Summary                                                                  |
+---------------------------------------------------------------------------------------------------+
| Decision Target: IOMAD Integration                                                                |
| Strategic Verdict: PERMANENT NO-GO                                                                |
| Selected Target Architecture: OPTION C (LMS-AH NATIVE LMS + SANDBOXED CODING ENGINE)             |
| Readiness: ARCHITECTURAL APPROVAL CONFIRMED (Implementation Pending Phase 1 Scoping)              |
+---------------------------------------------------------------------------------------------------+
```

#### Final Technical Justification:
1. **The Core Assumptions of IOMAD Have Been Disproven**:
   - IOMAD was evaluated under the premise that it would provide an off-the-shelf, multi-tenant learning API that could be controlled seamlessly from LMS-AH.
   - In-depth source code analysis proved that IOMAD’s REST APIs **do not support delegated per-tenant access**. They require system-level administrator privileges and accept unvalidated company IDs. Using IOMAD requires LMS-AH to build the exact same authorization, tenancy validation, and proxy layer that it would build for a native solution.
2. **Building the Bridge Costs More Than Building the LMS**:
   - Creating a secure, robust IOMAD integration (custom PHP plugin, defensive proxy, OIDC IdP, iframe cookie partition handling) is estimated at **8–10 person-weeks**.
   - Developing native course, module, enrollment, and gradebook tables directly in FastAPI with PostgreSQL RLS is estimated at **6–8 person-weeks**.
   - Building native LMS functionality is **faster, cheaper, and structurally permanent**.
3. **Elimination of Severe Architectural Debt**:
   - Adopting Option C permanently eliminates 562 extraneous Moodle tables, the PHP 8.3/Apache runtime container, upstream patch synchronization lag, and cross-origin iframe security risks.
   - It guarantees complete, engine-level tenant isolation using PostgreSQL `FORCE ROW LEVEL SECURITY`.
4. **Optimal Developer Experience & UI Harmony**:
   - Instructors and students enjoy a fluid, modern Single Page Application (SPA) built with React, TypeScript, Tailwind CSS, and shadcn/ui, avoiding jarring iframe transitions and double-navigation headers.

**Summary for Technical Leadership**:  
The investigation definitively concludes that attempting to fix and integrate IOMAD is an anti-pattern that creates compounding technical debt. We decisively recommend a **Permanent NO-GO for IOMAD** and confirm **Option C (Native LMS-AH Learning Architecture)** as the approved target architecture for Phase 1.

---

# Appendix: superseded Exercism / Piston / sandbox sections of the original draft (verbatim, kept so no earlier statement is lost)

These were replaced by the corrected, evidence-tagged text in the active FINDINGS.md. Claims here that lack saved output (little-sisters-essay run, --read-only flags, example JSON, Piston run observations) are unverified; see Appendix A of the active FINDINGS.md.

## [Original lines 133-221]
## 5. Exercism Technical Feasibility & Evaluation

### 5.1 Architecture & Verification `[PROVEN]`
- **Local Runner Execution**: The official `exercism/python-test-runner` Docker image was built and evaluated using the `little-sisters-essay` concept exercise.
- **Execution Sandboxing**: Ran with `--network none`, `--read-only`, and bounded compute limits.
- **Test Results**:
  - **Correct Solution**: Completed in **0.59 seconds** with `status: pass`.
  - **Failing Solution**: Completed in **0.48 seconds** with `status: fail`. Detailed assertion diffs and traceback were generated.
- **Standardized Output**: Emits Exercism Test Runner Specification v3 JSON (`results.json`), providing:
  - Global execution status (`pass`, `fail`, `error`).
  - Test-by-test breakdown (test name, status, duration, failure message).
  - Structured assertion diffs showing expected vs. actual output.

```json
{
  "status": "fail",
  "message": null,
  "tests": [
    {
      "test_code": "test_clean_up_spacing",
      "task_id": 1,
      "status": "pass",
      "message": null
    },
    {
      "test_code": "test_capitalize_title",
      "task_id": 1,
      "status": "fail",
      "message": "AssertionError: 'The quick brown fox' != 'The Quick Brown Fox'"
    }
  ],
  "version": 3
}
```

### 5.2 Platform vs. Curriculum Isolation `[DOCUMENTED]`
- **No Self-Hosted Platform API**: The Exercism platform backend (website, user progression, mentoring) is unsupported for private self-hosting and provides no public sync API.
- **Curriculum Availability**: Exercise problem sets (instructions, starter files, hints, and test cases) reside in independent GitHub repositories (e.g., `exercism/python`) and can be ingested directly.

---

## 6. Piston vs. Exercism Test Runner Comparative Analysis

### 6.1 Empirical Piston Evaluation `[PROVEN]` & `[DOCUMENTED]`
Piston container image `ghcr.io/engineer-man/piston:latest` was deployed and evaluated on the spike infrastructure:
1. **Container Privileges**: Fails to start unless granted `--privileged` mode to configure cgroup v2 subtree control (`/sys/fs/cgroup/isolate`).
2. **Filesystem Expectation**: Crashed on boot with `chown: cannot access '/piston': No such file or directory` unless a persistent volume is explicitly mounted at `/piston`.
3. **Zero Pre-Installed Runtimes**: `GET /api/v2/runtimes` returned an empty list `[]`. Language packages are not bundled in the base image.
4. **Dynamic Package Retrieval**: Attempting to query `GET /api/v2/packages` triggered an unhandled exception (`FetchError: connect ECONNREFUSED`) because Piston attempts to reach GitHub release assets at runtime, failing in network-isolated environments.

### 6.2 Environmental Limitations vs. Inherent Architectural Limitations

> [!NOTE]
> It is important to distinguish between the **environmental limitations** observed during this spike and the **inherent product limitations** of Piston:
> 
> - **Environmental Limitations**:
>   - The trial failed to execute Python code because the environment lacked internet connectivity to download packages on the fly, and no pre-built package archive was mounted into `/piston/packages`. In a connected or pre-seeded environment, Piston can install and execute supported runtimes.
> - **Inherent Architectural Limitations**:
>   - Piston requires a `--privileged` Docker container, creating an elevated security profile.
>   - Piston is exclusively an arbitrary execution harness (returning raw `stdout`, `stderr`, and exit code). It has **no** unit test framework integration, **no** test assertion parsers, **no** grading schema, and **no** curriculum metadata.
>   - Adopting Piston would require the LMS-AH team to build and maintain the entire grading, assertion, and test-reporting framework from scratch.

### 6.3 Feature & Operational Matrix

| Dimension | Exercism Test Runner | Piston Code Execution Engine |
| :--- | :--- | :--- |
| **Primary Purpose** | Automated test grading and unit test evaluation. | Arbitrary remote code execution (REPL / Run). |
| **Output Contract** | Standardized v3 JSON test reports (pass/fail per test, assertions, diffs). | Raw standard output (`stdout`), standard error (`stderr`), and exit code. |
| **Test Assertions** | **Built-in**: Runs pytest/unit-test frameworks natively against exercise test suites. | **None**: The host application must inject, compile, and parse test harnesses manually. |
| **Curriculum Integration**| Native mapping to Exercism exercise directory layout. | Completely agnostic; requires separate ingestion and file assembly. |
| **Security & Sandboxing** | Ephemeral, unprivileged containers run with `--network none` and `--read-only`. | Requires `--privileged` container on host; relies on internal cgroup v2 sub-isolation. |
| **Language Package Mgmt**| Self-contained per language image (`python-test-runner`, `javascript-test-runner`). | Dynamic runtime downloads or pre-baked package volumes required. |
| **Open Source License** | **AGPL-3.0** (Runner implementations). | **MIT** (API and core engine). |

---

## 7. Licensing, Security, and Operational Risk Analysis

### 7.1 Exercism Licensing & Legal Obligations `[DOCUMENTED]`
1. **Curriculum Repositories (MIT)**:
   - Verified in `spikes/phase0/src/exercism-python/LICENSE.md`: Copyright (c) Exercism, licensed under the permissive **MIT License**.
   - Permits free use, modification, distribution, and commercial inclusion provided copyright notices and disclaimer are preserved.
2. **Test Runner Repositories (AGPL-3.0)**:
   - Verified in `spikes/phase0/src/python-test-runner/LICENSE.md`: Licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.
   - **Critical Legal Consideration**: Running an AGPL-3.0 component inside an isolated Docker container does **not** automatically eliminate AGPL obligations. Under Section 13 (Remote Network Interaction), if a modified version of an AGPL program is operated on a network server to provide services to remote users, the corresponding source code of the modified version must be made available.
   - **Mitigation & Compliance**:
     - Keep runner containers strictly unmodified from upstream releases.
     - Communicate strictly via external process boundaries (`stdin`/`stdout`, volume mounts) and never link or import AGPL code into LMS-AH backend codebases.
     - **Requirement**: Formal open-source legal review is **REQUIRED** prior to production deployment to validate container separation compliance under applicable jurisdiction.

## [Original lines 237-251]

### 7.3 Coding Execution Sandbox Security Requirements `[DOCUMENTED]` & `[ASSUMPTION]`
To securely execute untrusted student submissions, the sandboxed evaluation environment must implement defense-in-depth across the following layers:
1. **Non-Root Execution**: Force execution under an unprivileged user (`--user 1000:1000`); enforce `--security-opt no-new-privileges:true` to block setuid privilege escalation.
2. **Capability Dropping**: Drop all kernel capabilities (`--cap-drop=ALL`).
3. **Filesystem Hardening**: Mount container root as read-only (`--read-only`), providing temporary storage solely via small in-memory tmpfs (`--tmpfs /tmp:rw,noexec,nosuid,size=64m`).
4. **Complete Network Disablement**: Execute with `--network none` to prevent data exfiltration, lateral network movement, or SSRF attacks.
5. **Process & Fork-Bomb Protection**: Constrain process tables using PID limits (`--pids-limit 64`).
6. **Resource Limits**: Restrict memory consumption (`--memory 256m`, `--memory-swap 256m`) and CPU cores (`--cpus 1.0`).
7. **Execution Timeouts**: Enforce dual hard timeouts: at the shell level (`timeout 10s ./run.sh`) and at the ARQ worker queue level (cancelling unresponsive jobs).
8. **Syscall Filtering (Seccomp & AppArmor)**: Apply strict seccomp profiles to block dangerous syscalls (`ptrace`, `bpf`, `mount`, `sys_chroot`, `kexec_load`).
9. **Docker Daemon Isolation**: The Docker socket (`/var/run/docker.sock`) must **never** be mounted into the web application container. Execution workers should run on dedicated, isolated runner nodes utilizing rootless Docker, or sandboxed runtime engines such as Google gVisor (`runsc`) or Kata Containers to prevent host kernel exploits.

---

