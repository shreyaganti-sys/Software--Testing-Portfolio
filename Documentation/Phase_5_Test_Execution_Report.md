# Phase 5 Test Execution Report – PathLab

| Field | Details |
|---|---|
| **Execution Period** | 2026-11-28 to 2026-11-30 |
| **Application Under Test** | PathLab (`http://localhost:5173` React/Vite + `http://localhost:8080` Spring Boot `dev` profile + PostgreSQL 19 `pathlab_db`) |
| **Test Accounts Used** | Verified Patients (IDs `8`, `9`), Unverified Patient (ID `7`), Temporary Staff (`test.admin@pathlab.local`, `test.labtech@pathlab.local`, `test.doctor@pathlab.local` created via `dev_staff_setup.sql`) |
| **Source of Truth** | [Test_Cases.md](../Test-Cases/Test_Cases.md) |

---

## 1. Master Test Case Execution Summary (`45` Planned/Verified Cases)

| Category | Total | Executed | Passed | Failed | Blocked | Not Executed |
|---|---:|---:|---:|---:|---:|---:|
| **Frontend Browser Verification (`FE-001`–`FE-013`)** | 13 | 13 | 8 | 5 | 0 | 0 |
| **Auth & Registration (`TC-AUTH-01`–`08`)** | 8 | 8 | 8 | 0 | 0 | 0 |
| **Patients & Patient Portal (`TC-PAT-01`–`05`)** | 5 | 4 | 3 | 1 | 1 | 0 |
| **Lab Test Catalog (`TC-TEST-01`–`04`)** | 4 | 4 | 3 | 1 | 0 | 0 |
| **Test Bookings (`TC-BOOK-01`–`03`)** | 3 | 3 | 1 | 2 | 0 | 0 |
| **Sample Tracking (`TC-SAMP-01`–`02`)** | 2 | 2 | 1 | 1 | 0 | 0 |
| **Test Results (`TC-RES-01`–`02`)** | 2 | 2 | 1 | 1 | 0 | 0 |
| **Report Generation (`TC-REP-01`–`02`)** | 2 | 2 | 2 | 0 | 0 | 0 |
| **Payments & Invoicing (`TC-PAY-01`–`02`)** | 2 | 2 | 1 | 1 | 0 | 0 |
| **Admin Dashboard (`TC-DASH-01`)** | 1 | 1 | 0 | 1 | 0 | 0 |
| **RBAC & Security (`TC-RBAC-01`–`02`)** | 2 | 2 | 0 | 2 | 0 | 0 |
| **Unimplemented Modules Check (`TC-UNIMP-01`)** | 1 | 1 | 1 | 0 | 0 | 0 |
| **Total Master Test Cases** | **45** | **44** | **29** | **15** | **1** | **0** |

- **Pass Rate (of Executed Master Cases)**: `29 / 44 = 65.91%`
- **Failure Rate (of Executed Master Cases)**: `15 / 44 = 34.09%`
- **Blocked Rate (of Total Master Cases)**: `1 / 45 = 2.22%` (`TC-PAT-05`)

*(Additional supporting automated executions — **34/34 JUnit 5 + Mockito unit tests** and **4/4 UI regression checks** — are detailed separately in [Unit_Test_Report.md](Unit_Test_Report.md) and [Selenium_Test_Report.md](Selenium_Test_Report.md) without double-counting.)*

---

## 2. Role-Based Login & Access Verification Matrix

| Role | Account Email | Login (`POST /api/auth/login`) | UI Login Redirect | Verified Access Behavior |
|---|---|---|---|---|
| **ADMIN** | `test.admin@pathlab.local` | `200 OK` (`ROLE_ADMIN`) | `/dashboard` | Can create/update/delete tests & patients, update payments, access `/dashboard/stats`, `/monthly-bookings`, `/test-distribution` (`200`). `/recent-activity` & `/bookings` hit `HTTP 500` after `TC-PAY-02` triggered `DEF-011`. |
| **LAB_TECH** | `test.labtech@pathlab.local` | `200 OK` (`ROLE_LAB_TECH`) | `/dashboard` *(UX defect)* | Can create patients (`201`), update bookings (`200`), manage samples (`200`), save/update/delete results (`200`/`204`), view `/tests`. Redirected to `/dashboard` on login where backend denies with `HTTP 500` (`DEF-003`). |
| **DOCTOR** | `test.doctor@pathlab.local` | `200 OK` (`ROLE_DOCTOR`) | `/dashboard` *(UX defect)* | Can update patients (`200`) and tests (`200`). Denied `DELETE /patients/{id}`, `DELETE /tests/{id}`, `DELETE /payments/{id}`, and `GET /dashboard/stats` — all returning `HTTP 500 Access Denied` instead of `403` (`DEF-003`). |
| **PATIENT** | `ui.browser.20261128190347@example.com` | `200 OK` (`ROLE_PATIENT`) | `/patient-client` | Can access `/patients/dashboard`, `/profile`, create bookings (`201`), download PDFs. **Security defect (`DEF-002`)**: can also view `/patients` PII in UI and execute unprotected `PUT /api/payments/{id}` (`200 OK`). |
| **Anonymous** | Unauthenticated | N/A | Redirects on `/patient-client` | Properly rejected (`401`) on `/patients/dashboard` & `/profile`, and `403` on `/dashboard/stats`. **Security defect (`DEF-002`)**: `GET /api/patients`, `/bookings`, `/payments`, `/samples` allowed (`200 OK` prior to `DEF-011`). |

---

## 3. Detailed Execution Log (`TC-*` Cases)

*(For `FE-001` through `FE-013`, see [Frontend_Verification_Results.md](../Test-Execution/Frontend_Verification_Results.md).)*

| TC ID | Execution Summary & Actual Steps | Expected Result | Actual Result | Status | Evidence / Defect |
|---|---|---|---|---|---|
| `TC-AUTH-01` | `POST /api/auth/register/patient` with existing email | `400` `"Email already in use"` | `HTTP 400` `{"message":"Email already in use"}` | **PASS** | `run_api_tests_phase5.py` |
| `TC-AUTH-02` | `POST /api/auth/register/user` using existing patient email | `400` `"Email already in use"` | `HTTP 400` `{"message":"Email already in use"}` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-AUTH-03` | `POST /api/auth/register/patient` with `gender="X"`, `dateOfBirth=null` | `400` field errors | `HTTP 400` field errors for `gender` & `dateOfBirth` | **PASS** | `run_api_tests_phase5.py` |
| `TC-AUTH-04` | `POST /api/auth/register/patient` with password len `7`, `8`, `256` | `7->400`, `8->201`, `256->400` | Len `7`: `400`; Len `8`: `201`; Len `256`: `400` | **PASS** | `run_api_tests_phase5.py` |
| `TC-AUTH-05` | `POST /api/auth/register/user` without admin creds & with `LAB_TECH` authorizer | Rejected (`400`) when admin exists | Both returned `HTTP 400` (`Admin credentials required...` / `Only ADMIN can authorize...`) | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-AUTH-06` | `POST /api/auth/login` with wrong password & unknown email | `400` `"Invalid credentials"` | Both returned `HTTP 400` `{"message":"Invalid credentials"}` | **PASS** | `run_api_tests_phase5.py` |
| `TC-AUTH-07` | `GET /api/auth/verify-email?token=invalid-uuid-123` | `400` `"Invalid token"` | `HTTP 400` `{"message":"Invalid token"}` | **PASS** | `run_api_tests_phase5.py` |
| `TC-AUTH-08` | `POST /api/auth/forgot-password` (SMTP off) + invalid reset token | `200` on forgot; `400` on bad reset token | `200` `{"message":"password reset email sent"}`; `400` `{"message":"Invalid token"}` | **PASS** | `run_api_tests_phase5.py`, `13_forgot_password_success.png` |
| `TC-PAT-01` | `GET /api/patients/8` and `GET /api/patients/999999` | `200` and `404` | `id=8` -> `200`; `id=999999` -> `404` | **PASS** | `run_api_tests_phase5.py` |
| `TC-PAT-02` | `POST /api/patients` as `LAB_TECH` | `201` with `isActive=true` | `HTTP 201` (patient `14`, `isActive: true`) | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-PAT-03` | `PUT` as `DOCTOR`, `DELETE` as `DOCTOR` (denied), `DELETE` as `ADMIN`, `GET` | `200`, `403`, `204`, `404` | `PUT` `200`; `DOCTOR DELETE` **`500 Access Denied`**; `ADMIN DELETE` `204`; `GET` `404` | **FAIL** | `DEF-003` |
| `TC-PAT-04` | Unauthenticated `GET /api/patients/dashboard` & `/profile` | `401 Unauthorized` | Both returned `HTTP 401` | **PASS** | `run_api_tests_phase5.py` |
| `TC-PAT-05` | Patient Portal `New Booking` modal in Chrome UI | Opens modal & creates booking | Patient 9 failed to load `/patient-client` (`DEF-011` cascade); Patient 8 check timed out when backend `PID 25748` stopped responding on `:8080` | **BLOCKED** | `task-418`, `task-429`, `DEF-011` |
| `TC-TEST-01` | `POST /api/tests` as `ADMIN` + `GET /api/tests/parameters/1` | `201` & `200` with 2 params | `HTTP 201` (test `1` CBC); `GET` `200` with Hemoglobin & WBC | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-TEST-02` | `POST /api/tests` with `price=0.00` and `parameters=[]` | `400 validation error` | `HTTP 400` field errors for `price` and `parameters` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-TEST-03` | `PUT /api/tests/1` as `DOCTOR` + UI view in `/tests` | `200` & rendered in UI | `HTTP 200` (price `500.0`); visible in `17_admin_tests_catalog.png` & `20_labtech_tests.png` | **PASS** | `17_admin_tests_catalog.png`, `20_labtech_tests.png` |
| `TC-TEST-04` | `DELETE /api/tests/3` as `DOCTOR` vs `ADMIN` | `403` then `204` | `DOCTOR` returned **`500 Access Denied`**; `ADMIN` returned `204` | **FAIL** | `DEF-003` |
| `TC-BOOK-01` | `POST /api/bookings` as `PATIENT` with `testIds=[1]` | `201` + 1 `COLLECTION_PENDING` sample + 1 `PENDING` payment | `HTTP 201` (`bookingId=1`); `samples=1 (COLLECTION_PENDING)`, `payment=500.0 (PENDING)` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-BOOK-02` | `POST /api/bookings` with `patientId=999999` and `bookingDate=null` | Clean `400`/`404` | Both returned **`HTTP 500`** (`Patient not found` / JPA `ConstraintViolationException`) | **FAIL** | `DEF-007` |
| `TC-BOOK-03` | `PUT /api/bookings/1` as `LAB_TECH` adding test `2` (`600.00`) | `bookingTests=2`, `samples=2`, `payment=1100.0` | `bookingTests=2`, **but `samples=1` and `payment_amount=500.0` unchanged** | **FAIL** | `DEF-008` |
| `TC-SAMP-01` | `PUT /api/samples/1` (`COLLECTED`->`IN_TRANSIT`->`RECEIVED`->`TESTED`) | `200` each | All 4 transitions returned `HTTP 200` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-SAMP-02` | `PUT /api/samples/2` (`DISCARDED` -> `TESTED`) | Rejected (`400`) | Accepted **`HTTP 200`** (`status="TESTED"`) | **FAIL** | `DEF-009` |
| `TC-RES-01` | `POST /api/bookings/1/tests/1/results` (`Hemoglobin="25.0"`) + `GET /results` | `200`, abnormal flag | Saved `200` (booking `COMPLETED`), **but `status` returned `"Normal"`** | **FAIL** | `DEF-010` |
| `TC-RES-02` | `PUT` then `DELETE /api/bookings/1/tests/1/results` + `GET /bookings/1` | `200`, `204`, status `PENDING` | `PUT` `200`, `DELETE` `204`, `bookingStatusAfterDelete=PENDING` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-REP-01` | `GET /api/bookings/1/results/pdf` | `200` `application/pdf` | `HTTP 200`, `application/pdf`, `3312` bytes, `%PDF-1.4` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-REP-02` | `GET /api/reports/all` (unimplemented endpoint check) | Fails (`401`/`403`/`404`) | `HTTP 403` (no `ReportController`) | **PASS** | `run_api_tests_phase5.py` |
| `TC-PAY-01` | `PUT /api/payments/1` (`PAID`) + `GET /api/payments/1/invoice/pdf` | `200` + PDF bytes | `PUT` `200` (`status="paid"`); PDF `200`, `2279` bytes, `%PDF-1.4` | **PASS** | [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| `TC-PAY-02` | Duplicate `POST /api/payments` on `bookingId=1` | Rejected (`400`/`409`) | **Succeeded (`HTTP 201`, payment `id=2`)**, breaking `Booking` `@OneToOne` queries across app | **FAIL** | `DEF-011` |
| `TC-DASH-01` | `GET /api/dashboard/{stats,monthly-bookings,test-distribution,recent-activity}` as `ADMIN` | All `200 OK` | First 3 returned `200`; `/recent-activity` returned **`HTTP 500 Duplicate Payment row`** (`DEF-011`) | **FAIL** | `DEF-011`, `16_admin_dashboard.png` |
| `TC-RBAC-01` | Anonymous `GET /patients,/bookings,/payments,/samples` & `PATIENT` `PUT /payments/1` | Rejected (`401`/`403`) | Anonymous `GET` returned `200` (prior to `DEF-011`); `PATIENT` `PUT /payments/1` returned **`200`** | **FAIL** | `DEF-002` |
| `TC-RBAC-02` | `LAB_TECH`, `DOCTOR`, `PATIENT` calling `GET /api/dashboard/stats` | `403 Forbidden` | All 3 returned **`HTTP 500 Access Denied`** | **FAIL** | `DEF-003`, `19_labtech...`, `21_doctor...` |
| `TC-UNIMP-01` | `GET /api/doctors`, `/api/prescriptions`, `/api/logs` | Rejected (`401`/`403`/`404`) | All 3 returned `HTTP 403` (unimplemented) | **PASS** | `run_api_tests_phase5.py` |

---

## 4. Limitations Observed During Execution
1. **SMTP Email Delivery Unavailable**: Local environment uses placeholder SMTP credentials (`MAIL_USERNAME`/`MAIL_PASSWORD`); `AuthService.sendEmailSafely()` logs `MailAuthenticationException` cleanly and pending tokens were retrieved via `dev`-only `GET /api/auth/dev/verification-token`.
2. **Backend Process Became Unresponsive After `task-418`**: After `task-418` finished screenshots `16`–`21`, `PID 25748` stopped returning HTTP responses (`curl --max-time 5` timed out with `0` bytes received), blocking `task-429` (`TC-PAT-05` Patient 8 New Booking UI check). Per safety rules, the backend process was neither terminated nor restarted.
3. **Code Coverage Not Measured**: JaCoCo line/branch coverage percentages were not measured; only actual JUnit execution pass/fail counts are reported.
