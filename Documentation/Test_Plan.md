# Software Test Plan – PathLab (Medical Laboratory Test and Report Management System)

| Field | Details |
|---|---|
| **Document ID** | `TP-PATHLAB-01` |
| **Application Under Test (AUT)** | PathLab (Pathology Laboratory Management System) |
| **College / Department** | Ramaiah Institute of Technology — Information Science and Engineering |
| **Subject** | Software Testing Portfolio |
| **Prepared By** | Student Tester (`[Student Name / USN Placeholder]`) |
| **Target Environment** | Local Windows 11 (`localhost:5173` React/Vite, `localhost:8080` Spring Boot `dev` profile, PostgreSQL 19 `pathlab_db`) |

---

## 1. Introduction

This Test Plan defines the strategy, scope, resources, environment, schedule, entry/exit criteria, and risk management approach for testing **PathLab**, a full-stack Pathology Laboratory Information Management System built with Spring Boot 3.5.5 (Java 21), React 18 (TypeScript + Vite), and PostgreSQL 19.

All planned testing activities align with the modules verified in [Module_Identification.md](../Module_Identification.md) and [Application_Overview.md](../Application_Overview.md).

---

## 2. Testing Objectives

1. Verify end-to-end functional correctness across implemented Patient, Lab Staff, and Admin workflows.
2. Validate data integrity and persistence in PostgreSQL (`pathlab_db`) across bookings, samples, test results, and offline payments.
3. Evaluate input validation, boundary conditions, and error handling across both React UI forms and Spring Boot REST endpoints.
4. Assess authentication (JWT issuance, email verification gating, logout token blacklisting) and Role-Based Access Control (RBAC) across `PATIENT`, `ADMIN`, `LAB_TECH`, and `DOCTOR`.
5. Measure white-box unit testability and exception handling in core Java service classes using JUnit 5 and Mockito.
6. Document reproducible, evidence-backed defects without fabricating results or claiming unimplemented features work.

---

## 3. Scope of Testing

### 3.1 Features to Be Tested (In Scope)
Based on actual source code inspection, the following implemented and partially implemented modules are in scope:
- **Module 1**: User Registration & Authentication (`/api/auth/**`, UI `/signup`, `/register`, `/register/patient`, `/login`, `/verify-email`, `/forgot-password`, `/reset-password`, and `dev`-only `/api/auth/dev/verification-token`).
- **Module 2**: Patient Management Staff CRUD (`/api/patients/**`, UI `/patients`).
- **Module 3**: Patient Self-Service Portal (`/api/patients/{dashboard,bookings,payments,profile}`, UI `/patient-client`).
- **Module 5**: Laboratory Test Catalog & Parameters (`/api/tests/**`, UI `/test-catalog`, `/tests`).
- **Module 6**: Test Booking Management (`/api/bookings/**`, UI `/bookings`, `NewBookingSection`).
- **Module 7**: Sample Collection & Tracking (`/api/samples/**`, UI `/samples`).
- **Module 8**: Test Result Management (`/api/bookings/{bookingId}/tests/{testId}/results`, `/results`, UI `/reports`).
- **Module 9**: On-the-fly PDF Report Generation (`/api/bookings/{bookingId}/results/pdf`).
- **Module 10**: Payment Management & PDF Invoice Generation (`/api/payments/**`, `/invoice/pdf`, UI `/payments`).
- **Module 11**: Admin Dashboard & Analytics (`/api/dashboard/**`, UI `/dashboard`).
- **Module 12**: Role-Based Access Control & Security (`SecurityConfig`, `JwtAuthenticationFilter`, `@PreAuthorize`, `ProtectedRoute`).

### 3.2 Features Excluded from Testing (Out of Scope / Unimplemented)
Verified absent in source code ([Module_Identification.md](../Module_Identification.md)):
- **Module 4 (Doctor Management & Prescriptions)**: Only `Role.DOCTOR` and `Prescription` entity/table exist; no controller, service, or UI exists.
- **Module 9 (Persistent `Report` Storage & Email Report Delivery)**: `Report` entity and `reportsApi` (`/api/reports/**`) have no backend `ReportController`; `report-template.html` is not wired.
- **Module 13 (Audit Logging & Cloudinary Upload)**: `LogEntry` entity and `cloudinary-http5` dependency have no active controller or service calls.
- **Online Payment Gateways (Stripe/Razorpay)** and **SMS/WhatsApp Notifications**: Listed in upstream README roadmap only; not implemented.
- **Production Deployment / Cloud Load Testing**: Testing is scoped to the local Windows 11 environment without stress/load testing.

---

## 4. Testing Types and Techniques

| Testing Type | Purpose in PathLab | Techniques / Methods |
|---|---|---|
| **Functional & System Testing** | Validate end-to-end lab workflows (Register -> Verify -> Login -> Book -> Sample -> Result -> Report/Invoice) | Manual browser verification, Selenium WebDriver |
| **Black-Box Testing** | Validate UI & API behavior without relying on internal code paths | Equivalence Partitioning, Boundary Value Analysis, Decision Table Testing, State Transition Testing |
| **White-Box Testing** | Inspect branches, conditions, loops, and exception handling in services/security | Code review, CFG/branch analysis, JUnit 5 + Mockito unit tests |
| **API / Integration Testing** | Verify REST request/response contracts, validation errors, DB persistence, and HTTP status codes | PowerShell/HTTP client & Postman collection (GET, POST, PUT, DELETE) |
| **Security & RBAC Testing** | Verify JWT validation, logout blacklisting, and role isolation (`PATIENT`, `LAB_TECH`, `DOCTOR`, `ADMIN`) | Negative auth probes, cross-role route/API testing |
| **Regression Testing** | Confirm bug fixes (e.g., `DEF-001` HTTP 500 registration fix) do not break existing flows | Re-execution of JUnit, API auth, and Selenium smoke checks |
| **Usability & Compatibility** | Check responsive layout, clear feedback messages, and zero severe console errors | Chrome browser inspection (`1440x900`) and console log capture |

---

## 5. Test Environment, Hardware & Software Requirements

### Hardware Requirements
- Processor: 64-bit x86_64 CPU (Windows 11)
- RAM: Minimum 8 GB (recommended 16 GB for concurrent JVM, PostgreSQL, Vite, and Chrome)
- Disk Space: >= 2 GB free for Maven `.m2` cache, `node_modules`, PostgreSQL data, and test evidence

### Software & Tools
| Component | Version / Configuration Used |
|---|---|
| Operating System | Windows 11 (`amd64`) |
| Java JDK | Oracle JDK `21.0.1` (`C:\Program Files\Java\jdk-21`) |
| Build Tool | Apache Maven `3.10.2` (`spring-boot-starter-parent` 3.5.5) |
| Node.js / npm | Node.js `v24.15.0`, npm `10.2.0` |
| Database | PostgreSQL Server `19.0` (`pathlab_db` on `localhost:5432`, Flyway V1) |
| Backend Runtime | `http://localhost:8080` (`--spring.profiles.active=dev`) |
| Frontend Runtime | `http://localhost:5173` (Vite `7.1.5`, `.env.local` -> `http://localhost:8080/api`) |
| Unit Testing | JUnit 5 (Jupiter) + Mockito + Spring Security Test |
| UI Automation | Python `3.15.2` + Selenium WebDriver `4.54.0` + Google Chrome (`headless=new`) |
| API Testing | Postman Collection (exportable JSON) + PowerShell `Invoke-WebRequest` |
| Version Control | Git `2.45.2` (`Software--Testing-Portfolio`) |

---

## 6. Test Schedule & Responsibilities

| Phase | Activity | Primary Deliverable(s) | Responsible |
|---|---|---|---|
| **Phase 1–2** | Source inspection, local setup, HTTP 500 fix, smoke verification | `Application_Overview.md`, `Frontend_Verification_Results.md` | Student Tester |
| **Phase 3** | Module & gap identification | `Module_Identification.md` | Student Tester |
| **Phase 4** | Test planning & black-box/white-box test design | `Test_Plan.md`, `Test_Scenarios.md`, `Test_Cases.md`, `Black_Box_Testing.md`, `White_Box_Testing.md` | Student Tester |
| **Phase 5** | Full API, Unit, Black-Box, White-Box, Regression, Postman & Selenium execution | `Test_Execution_Report.md`, `API_Testing_Report.md`, `Unit_Testing_Report.md`, `Regression_Testing_Report.md`, Postman collection | Student Tester |
| **Phase 6** | Defect consolidation & metrics summary | `Bug_Report.md`, `Test_Summary_Report.md` | Student Tester |
| **Phase 7** | Faculty demo guide, Final Report & GitHub submission | `Application_Demonstration_Guide.md`, `PathLab_Software_Testing_Final_Report.md`, `README.md` | Student Tester |

---

## 7. Entry Criteria and Exit Criteria

### Entry Criteria
- Backend compiled and running on `http://localhost:8080` connected to `pathlab_db` (Flyway validated).
- Frontend running on `http://localhost:5173` configured to communicate with `http://localhost:8080/api`.
- All 13 modules and incomplete areas documented in `Module_Identification.md`.
- Non-destructive test data strategy defined (use unique timestamped test emails/records; preserve existing user data).

### Exit Criteria
- All planned functional, black-box, white-box, API, and RBAC test cases executed and recorded with actual results (or explicitly marked `Blocked` / `Not Executed` with reasons).
- All observed defects logged with reproduction steps, severity, priority, and evidence in `Bug_Report.md`.
- Regression check completed for fixed defects (`DEF-001`) and JUnit + Postman + Selenium artifacts stored cleanly.
- Final Test Summary, Demonstration Guide, and Final Academic Report reviewed and ready for faculty evaluation.

---

## 8. Risks and Mitigation Strategies

| Risk | Likelihood | Impact | Mitigation Strategy |
|---|---|---|---|
| **Local SMTP failure blocks registration/reset** | High | High | Resolved via `AuthService.sendEmailSafely()` (`DEF-001`) and verified using `dev`-profile `GET /api/auth/dev/verification-token` without disabling verification. |
| **Existing DB records mutated during destructive CRUD tests** | Medium | High | Create dedicated test records with unique timestamps/prefixes and delete only test-created records (preserving pre-existing user data). |
| **No pre-seeded Staff/Admin test user in `pathlab_db`** | Medium | Medium | Inspect `users` table / bootstrap or create a dedicated test `ADMIN`/`LAB_TECH` account (only with user permission) for staff portal UI/API testing; mark dependent tests `Blocked` if unavailable. |
| **Chrome DevTools MCP attachment failure (`DevToolsActivePort`)** | High | Low | Already mitigated by running Selenium WebDriver `4.54.0` against installed Chrome with console logging and PNG screenshots. |
| **Security gaps (`permitAll` endpoints) expose test data** | High | Medium | Document as actual security defects (`DEF-002`, `DEF-003`) during testing rather than patching application code without user approval. |
