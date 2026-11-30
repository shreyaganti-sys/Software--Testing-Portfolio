# Defect Report – PathLab

| Field | Details |
|---|---|
| **Project** | PathLab Laboratory Management System |
| **Execution Period** | 2026-11-28 to 2026-11-30 |
| **Environment** | React 19 + Vite (`http://localhost:5173`), Spring Boot 3.5.5 (`dev`, `http://localhost:8080/api`), PostgreSQL 19 (`pathlab_db`) |
| **Total Logged Defects** | **12** (`1` Fixed & Regressed `PASS`, `11` Open — `10` verified dynamically via API/UI, `1` verified via JUnit `UtilUnitTests`) |

---

## 1. Defect Summary Register

| Defect ID | Summary | Module | Severity | Priority | Status | Related Case(s) |
|---|---|---|---|---|---|---|
| **DEF-001** | Patient registration & forgot-password failed with HTTP 500 `MailAuthenticationException` when SMTP unavailable | Auth & Email | Critical | P0 | **Fixed & Verified (Regression PASS)** | `TC-AUTH-04`, `TC-AUTH-08`, `REG-DEF001-UI`, `AuthServiceTest` |
| **DEF-002** | Missing RBAC on `SecurityConfig` (`permitAll`) & frontend `ProtectedRoute.tsx` exposes patient PII & payment writes | RBAC & Security | Critical | P0 | **Open** | `TC-RBAC-01`, `FE-012` |
| **DEF-003** | `GlobalExceptionHandler` catches `AccessDeniedException` as HTTP `500` instead of `403`, and non-Admin staff redirect to `/dashboard` | RBAC / Error Handling | High | P1 | **Open** | `TC-PAT-03`, `TC-TEST-04`, `TC-RBAC-02`, `FE-011` |
| **DEF-004** | Password min-length mismatch: frontend accepts `>= 6` chars, backend requires `>= 8` chars | Patient Registration | Medium | P2 | **Open** | `FE-004` |
| **DEF-005** | `LoginPage.tsx` hardcodes `"Invalid input or user type."` for all errors including `403 Email not verified` | Login UI | Low | P3 | **Open** | `FE-006` |
| **DEF-006** | `VerifyEmailPage.tsx` calls `/api/auth/verify-email` twice under React 18 `StrictMode`, logging HTTP `400` on 2nd call | Verification UI | Low | P3 | **Open** | `FE-007` |
| **DEF-007** | `POST /api/bookings` returns HTTP `500` instead of `400`/`404` for nonexistent `patientId` or `null` `bookingDate` | Bookings | High | P1 | **Open** | `TC-BOOK-02` |
| **DEF-008** | `PUT /api/bookings/{id}` adds test to `booking_tests` without creating new `Sample` or updating `Payment.amount` | Bookings / Samples / Payments | High | P1 | **Open** | `TC-BOOK-03` |
| **DEF-009** | `PUT /api/samples/{id}` allows invalid backward state transition `DISCARDED -> TESTED` (`HTTP 200`) | Sample Tracking | Medium | P2 | **Open** | `TC-SAMP-02` |
| **DEF-010** | `TestResultService.determineStatus()` stub hardcodes `"Normal"` regardless of numeric reference range (`Hemoglobin="25.0"`) | Test Results | Medium | P2 | **Open** | `TC-RES-01` |
| **DEF-011** | Duplicate `POST /api/payments` on already-paid booking allowed (`201`), breaking `@OneToOne` queries app-wide (`HTTP 500`) | Payments / Bookings / Portal / Dashboard | Critical | P0 | **Open** | `TC-PAY-02`, `TC-DASH-01`, `TC-PAT-05` |
| **DEF-012** | `JwtUtil.generateAccessToken()` calls `.setSubject()` before `.setClaims()`, wiping `sub` claim to `null` | JWT Utility | Low | P3 | **Open** *(Unit Test)* | `UtilUnitTests` |

---

## 2. Detailed Defect Specifications

### DEF-001: Registration & Forgot-Password Failed on SMTP Authentication Error
- **Status**: **Fixed & Verified (Regression PASS)**
- **Root Cause**: `AuthService.registerPatient()` and `AuthService.forgotPassword()` allowed synchronous `EmailService` `MailAuthenticationException` to propagate as HTTP `500`, preventing local verification without real Gmail credentials.
- **Fix Applied (Pre-Phase 5 Environment Enablement)**: `AuthService.sendEmailSafely()` wraps mail dispatch in a defensive handler (`WARN` logged, token preserved); `DevAuthToolsController` exposes verification token lookup strictly under `dev` profile.
- **Regression Evidence**: `AuthServiceTest` (`13/13` pass), `run_api_tests_phase5.py` (`POST /api/auth/register/patient` 8-char password `201 Created`, `POST /api/auth/forgot-password` `200 OK`), and Selenium [13_forgot_password_success.png](../Test-Evidence/screenshots/13_forgot_password_success.png).

---

### DEF-002: Broken Access Control on Core API Endpoints and Frontend Staff Routes
- **Severity / Priority**: Critical / P0 | **Status**: **Open**
- **Location**: `SecurityConfig.java`, `ProtectedRoute.tsx`
- **Preconditions**: Backend running (`http://localhost:8080`), frontend running (`http://localhost:5173`).
- **Steps to Reproduce**:
  1. Unauthenticated: Send `GET /api/patients`, `GET /api/bookings`, `GET /api/payments`, `GET /api/samples` with no `Authorization` header.
  2. Authenticated as `PATIENT`: Send `PUT /api/payments/1` with `{"paymentStatus": "PAID"}`.
  3. In Chrome UI logged in as `PATIENT`, navigate directly to `http://localhost:5173/patients`.
- **Expected Result**: Unauthenticated requests rejected (`401`); `PATIENT` denied (`403`) on `/patients` and `PUT /payments/1`.
- **Actual Result**: Unauthenticated `GET` requests returned **`HTTP 200 OK`**; `PATIENT` `PUT /api/payments/1` returned **`HTTP 200 OK`** (`{"id":1,"status":"paid"}`); `PATIENT` viewed full patients table PII (`name`, `email`, `contactNumber`, `age`, `gender`) in UI.
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json), [11b_patient_accessing_staff_patients.png](../Test-Evidence/screenshots/11b_patient_accessing_staff_patients.png).

---

### DEF-003: Access Denied Returns HTTP 500 & Non-Admin Staff Redirected to `/dashboard`
- **Severity / Priority**: High / P1 | **Status**: **Open**
- **Location**: `GlobalExceptionHandler.java`, `LoginPage.tsx`, `Sidebar.tsx`
- **Steps to Reproduce**:
  1. Authenticate as `DOCTOR` (`test.doctor@pathlab.local`) and execute `DELETE /api/patients/14`, `DELETE /api/tests/3`, `DELETE /api/payments/1`, or `GET /api/dashboard/stats`.
  2. Authenticate in Chrome UI as `LAB_TECH` (`test.labtech@pathlab.local`) or `DOCTOR` (`test.doctor@pathlab.local`).
- **Expected Result**: Backend returns `HTTP 403 Forbidden`; UI lands on an authorized route (e.g., `/tests` or `/bookings`) and hides `Dashboard` from non-Admin staff.
- **Actual Result**: Backend returned **`HTTP 500`** `{"timestamp":...,"message":"Access Denied","details":"uri=..."}` because `@ExceptionHandler(Exception.class)` caught Spring Security's `AccessDeniedException`. In UI, both `LAB_TECH` and `DOCTOR` redirected to `/dashboard` on login and showed `"Failed to load dashboard data. Please try again later."`
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json), [11a_patient_accessing_admin_dashboard.png](../Test-Evidence/screenshots/11a_patient_accessing_admin_dashboard.png), [19_labtech_redirect_dashboard_denied.png](../Test-Evidence/screenshots/19_labtech_redirect_dashboard_denied.png), [21_doctor_redirect_dashboard_denied.png](../Test-Evidence/screenshots/21_doctor_redirect_dashboard_denied.png).

---

### DEF-004: Password Minimum Length Mismatch Between Frontend (`6`) and Backend (`8`)
- **Severity / Priority**: Medium / P2 | **Status**: **Open**
- **Location**: `PatientRegisterPage.tsx` vs `RegisterPatientRequest.java` (`@Size(min = 8)`)
- **Steps to Reproduce**: Open `/patient-register`, fill valid patient fields with a 6-character password (`"Pass12"`), and submit.
- **Expected Result**: Inline client-side validation requires 8 characters before network submission (or rules match backend).
- **Actual Result**: Client validation passed and submitted `POST /api/auth/register/patient`, which returned `HTTP 400`.
- **Evidence**: [04_register_6char_validation_mismatch.png](../Test-Evidence/screenshots/04_register_6char_validation_mismatch.png).

---

### DEF-005: Unverified Login Error Banner Masks Backend `403` Reason
- **Severity / Priority**: Low / P3 | **Status**: **Open**
- **Location**: `LoginPage.tsx`
- **Steps to Reproduce**: Register a patient without verifying email (Patient ID `7`), then submit valid credentials on `/login`.
- **Expected Result**: UI displays `"Email not verified. Please verify your email before logging in."`
- **Actual Result**: Backend returned `403`, but `LoginPage.tsx` displayed generic `"Invalid input or user type."`
- **Evidence**: [06_login_unverified_rejected.png](../Test-Evidence/screenshots/06_login_unverified_rejected.png).

---

### DEF-006: Double `/verify-email` Request Under React `StrictMode`
- **Severity / Priority**: Low / P3 | **Status**: **Open**
- **Location**: `VerifyEmailPage.tsx`
- **Steps to Reproduce**: Open `/verify-email?token=<valid_token>` in Chrome Dev mode (`localhost:5173`).
- **Expected Result**: Single `GET /api/auth/verify-email` call with `0` console errors.
- **Actual Result**: Effect executed twice; 1st call returned `200`, 2nd call returned `HTTP 400` (`Invalid/consumed token`), logging console `SEVERE` error while UI rendered success state.
- **Evidence**: [07_verify_email_success.png](../Test-Evidence/screenshots/07_verify_email_success.png).

---

### DEF-007: `POST /api/bookings` Returns HTTP `500` on Invalid `patientId` or `null` `bookingDate`
- **Severity / Priority**: High / P1 | **Status**: **Open**
- **Location**: `CreateBookingRequest.java`, `BookingService.java`
- **Steps to Reproduce**:
  1. `POST /api/bookings` with `patientId: 999999`.
  2. `POST /api/bookings` with valid `patientId` and `bookingDate: null`.
- **Expected Result**: `HTTP 404` for nonexistent patient; `HTTP 400` for missing `bookingDate`.
- **Actual Result**: Both calls returned **`HTTP 500`**: `"Patient not found with id: 999999"` and Hibernate `ConstraintViolationException` on `booking_date`.
- **Evidence**: `run_api_tests_phase5.py`.

---

### DEF-008: Updating Booking Tests Fails to Synchronize Samples and Payment Total
- **Severity / Priority**: High / P1 | **Status**: **Open**
- **Location**: `BookingService.updateBooking()`
- **Steps to Reproduce**:
  1. Create `bookingId=1` with `testIds=[1]` (`CBC`, ₹500.00) -> creates 1 `Sample` and `Payment` `amount=500.00`.
  2. Call `PUT /api/bookings/1` as `LAB_TECH` with `testIds=[1, 2]` (adding `Lipid Profile`, ₹600.00).
- **Expected Result**: `bookingTests=2`, `samples=2`, and `payment.amount=1100.0`.
- **Actual Result**: `GET /api/bookings/1` showed `bookingTests=2`, **but `samples=1` and `payment.amount=500.0` remained stale**.
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json).

---

### DEF-009: `SampleService.updateSample()` Accepts Invalid State Transition `DISCARDED -> TESTED`
- **Severity / Priority**: Medium / P2 | **Status**: **Open**
- **Location**: `SampleService.java`
- **Steps to Reproduce**: Set `Sample 2` status to `DISCARDED` (`200 OK`), then call `PUT /api/samples/2` with `{"status": "TESTED"}`.
- **Expected Result**: `HTTP 400 Bad Request` rejecting transition out of terminal state `DISCARDED`.
- **Actual Result**: Returned **`HTTP 200 OK`** with `status="TESTED"`.
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json).

---

### DEF-010: `TestResultService.determineStatus()` Hardcodes `"Normal"` Regardless of Reference Range
- **Severity / Priority**: Medium / P2 | **Status**: **Open**
- **Location**: `TestResultService.java`
- **Steps to Reproduce**:
  1. Save result on `bookingId=1`, `testId=1` for `Hemoglobin` (`normalRange="13.5-17.5"`) with `resultValue="25.0"`.
  2. Call `GET /api/bookings/1/results`.
- **Expected Result**: Result flagged as `"Abnormal"` / `"High"`.
- **Actual Result**: `GET /api/bookings/1/results` returned `resultValue: "25.0"`, `status: "Normal"`. Also verified via `TestResultServiceTest`.
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json), `TestResultServiceTest.java`.

---

### DEF-011: Duplicate Payment Creation Breaks `@OneToOne` Mapping & Cascades HTTP `500` Across Portal, Bookings, Samples & Dashboard
- **Severity / Priority**: Critical / P0 | **Status**: **Open**
- **Location**: `V1__init.sql` (`payments.booking_id` missing `UNIQUE` constraint), `PaymentService.createPayment()`, `Booking.java` (`@OneToOne` `Payment`)

#### Exact Steps to Reproduce Cascading Failure on Patient 9
1. **Authenticate as Patient 9** (`ui.browser.20261128190347@example.com`) via `POST /api/auth/login`.
2. **Create a booking** for Patient 9 via `POST /api/bookings` (`{"patientId": 9, "testIds": [1], "bookingDate": "2026-12-01"}`) -> returns `201 Created` (`bookingId = 1`), automatically inserting **`Payment` ID `1`** for `booking_id = 1`.
3. **Create a second payment for the same booking** via `POST /api/payments` (`{"bookingId": 1, "amount": 100.00, "paymentStatus": "PENDING"}`) -> **`HTTP 201 Created`** returns **`Payment` ID `2`** instead of rejecting (`400`/`409`), leaving two rows in `payments` referencing `booking_id = 1`.
4. **Log into the Frontend UI as Patient 9** (`/login` -> `/patient-client`) or invoke `GET /api/patients/bookings` with Patient 9's Bearer JWT.
5. **Observe cascading impact across staff & patient APIs/UIs**:
   - `PatientClientPage.tsx` calls `Promise.all([getProfile(), getDashboard(), getBookings(), getPayments()])`. Because `GET /api/patients/bookings` queries `Booking` entities with a JPA `@OneToOne` `Payment` association, Hibernate fails with **`HTTP 500`**:
     - `"More than one row with the given identifier was found: 1, for class: com.pathlab.entity.Payment"`
   - `PatientClientPage.tsx` aborts rendering the `"Welcome back!"` dashboard and displays `"Failed to load data. Please try again later."` (causing Selenium `task-418` to time out at line 140 waiting for `"Welcome back!"`).
   - Simultaneously, `GET /api/bookings`, `GET /api/payments`, `GET /api/samples`, `GET /api/bookings/1/results`, and `GET /api/dashboard/recent-activity` all fail with **`HTTP 500`**.
   - In Chrome UI (`ADMIN`), `/dashboard` recent activity shows error/empty rows and `/bookings` fails to load bookings.

- **Note on Patient 8 (`TC-PAT-05`)**: Whether Patient 8's `New Booking` modal works cleanly in Chrome (`verify_staff_rbac_ui.py`) remains **BLOCKED** (not confirmed), because during `task-429` the already-running backend process (`PID 25748` on port `8080`) stopped returning HTTP responses (`curl.exe --max-time 5` timed out with `0` bytes received), causing Selenium to time out during initial `ADMIN` login before reaching Patient 8.
- **Evidence**: [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json), [16_admin_dashboard.png](../Test-Evidence/screenshots/16_admin_dashboard.png), [18_admin_bookings.png](../Test-Evidence/screenshots/18_admin_bookings.png).

---

### DEF-012: `JwtUtil.generateAccessToken()` Overwrites Subject Claim (`sub`)
- **Severity / Priority**: Low / P3 | **Status**: **Open** *(Verified via Unit Test & Code Inspection)*
- **Location**: `JwtUtil.java`
- **Observed Evidence**: `generateAccessToken()` calls `.setSubject(subject)` before `.setClaims(claims)`, overwriting the `sub` claim with `null`. Verified by `UtilUnitTests.generateAndParseToken_retainsCustomClaims_butOverwritesSubject()` (`assertNull(parsed.getSubject())` passed).

---

## 3. Additional Static / Code-Level Observations (Unmodified App Code)
- `ReportsPage.tsx` hardcodes `enteredBy: 1` when saving test results instead of using the logged-in user's ID.
- `PaymentService.createPayment()` sets `paidAt = LocalDateTime.now()` even when `paymentStatus` is `PENDING` (verified in `PaymentServiceTest`).
- `App.tsx` contains duplicate `/register` route definitions (first renders `SignupPage`, second unreachable).
- `patientClientApi.updateBookingTests()` targets `/patients/${bookingId}` rather than `/bookings/${bookingId}`.
