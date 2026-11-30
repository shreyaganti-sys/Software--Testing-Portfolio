# Software--Testing-Portfolio
Subject: Software Testing
Name: Akash K S USN: 1MS24IS401
Name: Akash Shivanand USN: 1MS24IS402
Name: Shreya K G USN: 1MS24IS412

---

## Project Description

**PathLab – Pathology Laboratory Management System** is a full-stack web application used to manage patient registrations, patient self-service access, laboratory test catalogs and parameters, test bookings, sample collection tracking, diagnostic test result entry, PDF lab report/invoice generation, offline payments, and admin analytics.

This portfolio documents the systematic end-to-end software testing of the PathLab application across planning, module analysis, black-box/white-box test design, automated and manual execution, defect tracking, and regression verification — storing all plans, test cases, automation scripts, screenshots, and reports in version control.

---

## Objectives of the Project

1. To understand the modules and functionalities of the PathLab application.
2. To prepare a test plan and design test cases using suitable testing techniques.
3. To execute test cases and record actual results.
4. To identify and document software defects.
5. To perform additional testing using tools such as JUnit, Selenium, or Postman.
6. To prepare test execution summaries and maintain all project deliverables in GitHub.
7. To demonstrate the testing process and results to faculty.

---

## Tools & Environment

| Category | Tool / Technology | Version / Configuration |
|---|---|---|
| **Application Backend** | Spring Boot (Java) | Spring Boot `3.5.5`, Oracle JDK `21.0.1`, Apache Maven `3.10.2` (`dev` profile, `http://localhost:8080/api`) |
| **Application Frontend** | React + TypeScript + Vite | React `18`, Vite `7.1.5` (`http://localhost:5173`) |
| **Database** | PostgreSQL + Flyway | PostgreSQL Server `19.0`, database `pathlab_db` (`localhost:5432`) |
| **Unit Testing** | JUnit 5 + Mockito | Maven Surefire `3.5.3` + Spring Security Test |
| **API Testing** | Postman + Python `urllib` | Postman Collection v2.1 JSON + automated Python HTTP scripts |
| **UI Automation** | Selenium WebDriver | Python `3.15.2`, Selenium `4.54.0`, Google Chrome (`headless=new`, `1440x900`) |
| **Version Control** | Git + GitHub | Git `2.45.2` |

---

## Testing Scope

### In Scope (10 Active Implemented / Partially Implemented Modules & Security)
1. **Module 1**: User Registration & Authentication (`/api/auth/**`, email verification & `dev` verification token lookup, password reset, JWT logout blacklisting)
2. **Module 2**: Patient Management Staff CRUD (`/api/patients/**`, `/patients`)
3. **Module 3**: Patient Self-Service Portal (`/api/patients/{dashboard,bookings,payments,profile}`, `/patient-client`)
4. **Module 5**: Laboratory Test Catalog & Parameters (`/api/tests/**`, `/test-catalog`, `/tests`)
5. **Module 6**: Test Booking Management (`/api/bookings/**`, `/bookings`, `NewBookingSection`)
6. **Module 7**: Sample Collection & Tracking (`/api/samples/**`, `/samples`)
7. **Module 8**: Test Result Management (`/api/bookings/{bookingId}/tests/{testId}/results`, `/reports`)
8. **Module 9 (Partial)**: On-the-fly PDF Lab Report Generation (`/api/bookings/{bookingId}/results/pdf`)
9. **Module 10**: Payments & PDF Invoice Generation (`/api/payments/**`, `/invoice/pdf`, `/payments`)
10. **Module 11 & 12**: Admin Dashboard Analytics (`/api/dashboard/**`, `/dashboard`) and Role-Based Access Control (`PATIENT`, `LAB_TECH`, `DOCTOR`, `ADMIN`)

### Out of Scope / Verified Unimplemented Modules
- **Module 4**: Doctor Management & Prescriptions (only `Role.DOCTOR` and `Prescription` table exist; no controller, service, or UI)
- **Module 9 (Persistent Reports & Email Delivery)**: `Report` table and `/api/reports/**` have no backend `ReportController`
- **Module 13**: Audit Logging (`LogEntry` table) & Cloudinary Upload (`cloudinary-http5` dependency unused)
- Online payment gateways (Stripe/Razorpay), SMS/WhatsApp notifications, and cloud load testing

---

## Execution Summary (Phase 5)

To keep reporting accurate and avoid double-counting, **master test cases**, **supporting JUnit unit tests**, **raw HTTP API probes**, and **Selenium browser runs** are reported separately:

### 1. Master Test Case Portfolio (`Test-Cases/Test_Cases.md`)
| Suite | Planned | Executed | Passed | Failed | Blocked | Not Executed |
|---|---:|---:|---:|---:|---:|---:|
| **Frontend Browser Verification (`FE-001`–`FE-013`)** | 13 | 13 | 8 | 5 | 0 | 0 |
| **Functional, API, E2E & RBAC (`TC-AUTH`..`TC-UNIMP`)** | 32 | 31 | 21 | 10 | 1 | 0 |
| **Total Master Test Cases** | **45** | **44** | **29** | **15** | **1** | **0** |

- **Execution Rate**: `97.78%` (`44 / 45`) | **Pass Rate (Executed)**: `65.91%` (`29 / 44`) | **Blocked**: `1` (`TC-PAT-05`)

### 2. Supporting Automation & Probe Runs
- **Unit Testing (JUnit 5 + Mockito)**: **34 / 34 passed** (`BUILD SUCCESS`, `PathLabApplicationTests` excluded; code coverage % not measured with JaCoCo).
- **API Testing**: **81 raw HTTP requests** executed (`25` non-staff/auth requests in `run_api_tests_phase5.py` + `56` staff/RBAC/workflow requests in `run_staff_and_rbac_api_tests.py`).
- **Selenium UI Runs**:
  - Run 1 (`verify_frontend_browser.py`): `13` executed (`8` passed, `5` failed)
  - Run 2 (`verify_additional_ui_and_regression.py`): `4` executed (`4` passed)
  - Run 3 (`verify_staff_rbac_ui.py` — `ADMIN`, `LAB_TECH`, `DOCTOR` + Pt 9): `6` staff checks (`2` passed, `4` failed) + Pt 9 timed out on `DEF-011` cascade
  - Run 4 (`verify_staff_rbac_ui.py` retest): Blocked at `ADMIN` login when backend `:8080` stopped responding (`TC-PAT-05` remains `Blocked`)

### 3. Defect Summary (`DEF-001` – `DEF-012`)
- **Fixed & Verified (Regression PASS)**: `DEF-001` (SMTP `MailAuthenticationException` breaking registration/forgot-password)
- **Open Critical Defects (`2`)**: `DEF-002` (Missing RBAC on `SecurityConfig` `permitAll` & `ProtectedRoute`), `DEF-011` (Duplicate `POST /api/payments` breaks JPA `@OneToOne` queries with `HTTP 500` across `/bookings`, `/payments`, `/samples`, `/patients/bookings`, and `/dashboard/recent-activity`)
- **Open High/Medium/Low Defects (`9`)**: `DEF-003` (`AccessDeniedException` -> `HTTP 500` & staff redirect to `/dashboard`), `DEF-004` (password min-length `6` vs `8`), `DEF-005` (`403` unverified login generic message), `DEF-006` (double `/verify-email` call in `StrictMode`), `DEF-007` (booking `HTTP 500` on invalid `patientId`/null date), `DEF-008` (`PUT /bookings/{id}` fails to sync samples/payment), `DEF-009` (`DISCARDED -> TESTED` allowed), `DEF-010` (`determineStatus()` stub returns `"Normal"`), `DEF-012` (`JwtUtil` `.setClaims()` overwrites `sub` — verified via unit test)

---

## Repository Folder Structure

```text
Software-Testing-Portfolio/
├── .gitignore
├── README.md
├── Application_Overview.md
├── Module_Identification.md
├── Documentation/
│   ├── Test_Plan.md
│   ├── Phase_5_Test_Execution_Report.md
│   ├── API_Test_Report.md
│   ├── Unit_Test_Report.md
│   ├── Selenium_Test_Report.md
│   ├── Defect_Report.md
│   ├── Regression_Testing_Report.md
│   └── Final_Test_Summary.md
├── Test-Cases/
│   ├── Test_Scenarios.md
│   ├── Test_Cases.md
│   ├── Black_Box_Testing.md
│   └── White_Box_Testing.md
├── Test-Execution/
│   └── Frontend_Verification_Results.md
└── Test-Evidence/
    ├── PathLab_API_Tests.postman_collection.json
    ├── dev_staff_setup.sql
    ├── dev_staff_cleanup.sql
    ├── run_api_tests_phase5.py
    ├── run_staff_and_rbac_api_tests.py
    ├── staff_rbac_api_results.json
    ├── verify_frontend_browser.py
    ├── verify_additional_ui_and_regression.py
    ├── verify_staff_rbac_ui.py
    └── screenshots/
        ├── 01_home_page.png ... 15_register_route_check.png
        └── 16_admin_dashboard.png ... 21_doctor_redirect_dashboard_denied.png
```
