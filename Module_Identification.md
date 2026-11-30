# Module Identification – PathLab (Medical Laboratory Test and Report Management System)

This document identifies and analyzes every candidate and implemented module in **PathLab** based strictly on direct inspection of the backend (`app/pathlab-backend`) and frontend (`app/pathlab-frontend`) source code and database schema (`V1__init.sql`).

---

## Summary Matrix of Candidate Modules

| # | Module Name | Implementation Status | Backend Components | Frontend Components |
|---|---|---|---|---|
| 1 | User Registration & Authentication | **Implemented** (with dev-mode & validation gaps) | `AuthController`, `AuthService`, `DevAuthToolsController`, `EmailService` | `SignupPage`, `RegisterPage`, `PatientRegisterPage`, `LoginPage`, `VerifyEmailPage`, `ForgotPasswordPage`, `ResetPasswordPage` |
| 2 | Patient Management (Staff CRUD) | **Implemented** (missing GET RBAC) | `PatientController`, `PatientService`, `PatientRepository` | `PatientsPage` (`/patients`) |
| 3 | Patient Self-Service Portal | **Partially Implemented** (`updateBookingTests` broken) | `PatientClientController`, `AuthHelper` | `PatientClientPage` (`/patient-client`) |
| 4 | Doctor Management & Prescriptions | **Unimplemented** (role & DB table only) | `Role.DOCTOR`, `Prescription` entity/repo (no controller/service) | None |
| 5 | Laboratory Test Catalog & Parameters | **Implemented** | `TestsController`, `TestService`, `TestEntity`, `TestParameter` | `TestPage` (`/tests`), `TestCatlog` (`/test-catalog`) |
| 6 | Test Booking Management | **Partially Implemented** (`updateBooking` sync gap) | `BookingsController`, `BookingService`, `Booking`, `BookingTest` | `BookingsPage` (`/bookings`), `PatientClientPage` (`NewBookingSection`) |
| 7 | Sample Collection & Tracking | **Implemented** (no barcode generation) | `SampleController`, `SampleService`, `Sample`, `SampleStatus` | `SamplePage` (`/samples`) |
| 8 | Test Result Management | **Partially Implemented** (`determineStatus` stubbed) | `BookingResultsController`, `TestResultService`, `TestResult` | `ReportsPage` (`/reports`) |
| 9 | Report Generation & Delivery | **Partially Implemented** (no `ReportController` persistence or email delivery) | `BookingResultsController` (`/results/pdf`), `PdfService`, `report.ftl`, unused `Report` entity | `ReportsPage`, `PatientClientPage` (`resultsApi.downloadReport`), unused `reportsApi` |
| 10 | Payment Management & Invoicing | **Implemented** (offline payments + PDF invoice; duplicate payment guard only in UI) | `PaymentController`, `PaymentService`, `PaymentMapper`, `invoice.ftl` | `PaymentsPage` (`/payments`), `PatientClientPage` (`paymentsApi.downloadInvoice`) |
| 11 | Admin Dashboard & Analytics | **Implemented** (broken `AccessDenied` HTTP status handling) | `DashboardController`, `DashboardService` | `Dashboard` (`/dashboard`) |
| 12 | Role-Based Access Control (RBAC) | **Partially Implemented** (major security gaps) | `SecurityConfig`, `JwtAuthenticationFilter`, `JwtUtil`, `@PreAuthorize` | `ProtectedRoute`, `AuthContext`, `Sidebar` |
| 13 | Audit Logging & Cloud Storage | **Unimplemented** (skeleton only) | `LogEntry` / `LogEntryRepository`, `cloudinary-http5` dependency | None |

---

## Detailed Module Breakdown

---

### Module 1: User Registration & Authentication
- **Implementation Status**: **Implemented**
- **Purpose**: Manages patient and staff registration, email verification tokens, JWT login/logout, token blacklisting, and password recovery.
- **Description**: Supports separate onboarding flows for `PATIENT` (`patients` table) and staff `USER` (`users` table with `ADMIN`, `LAB_TECH`, `DOCTOR`). Passwords are BCrypt-hashed and tracked in `password_history`. Email verification and password reset generate UUID tokens with 24-hour and 2-hour expiry windows, respectively.
- **User Roles**: Public (unauthenticated) for register/login/verify/forgot/reset; Authenticated (`PATIENT`, `ADMIN`, `LAB_TECH`, `DOCTOR`) for logout; `ADMIN` credentials required to register additional staff once an `ADMIN` exists.
- **Main Functionalities**:
  - Patient registration (`isActive=false` until verified).
  - Staff registration (first `ADMIN` bootstraps freely; subsequent staff require active `ADMIN` email & password).
  - Email verification token validation and account activation.
  - Role/type-aware JWT login (10,800s TTL in `application.properties`, though `JwtResponse.expiresIn` returns hardcoded `900`).
  - JWT logout via `blacklisted_jwts` table.
  - Forgot-password and reset-password with `password_history` logging.
  - Local dev-only token lookup (`DevAuthToolsController`, active only when `@Profile({"dev", "local"})` and `app.dev-tools.enabled=true`).
- **Input Fields**:
  - *Patient Registration (`RegisterPatientRequest`)*: `name` (`@NotBlank`, max 100), `gender` (`[MFO]`), `dateOfBirth` (`@NotNull`, `LocalDate`), `contactNumber` (max 15), `email` (`@NotBlank`, `@Email`), `password` (`@Size(min=8, max=255)`), `address`.
  - *Staff Registration (`RegisterUserRequest`)*: `name`, `email`, `password` (`min=8`), `role` (`ADMIN`/`LAB_TECH`/`DOCTOR`), `adminEmail`, `adminPassword`.
  - *Login (`LoginRequest`)*: `email`, `password`, `userType` (`PATIENT` or `USER`).
  - *Forgot/Reset Password*: `email`, `userType`; `token`, `newPassword` (`min=8`).
- **Expected Output**:
  - `201 Created` (`{"message": "verification email sent"}`) on registration.
  - `200 OK` with `JwtResponse` (`accessToken`, `tokenType: "Bearer"`, `expiresIn: 900`) on login.
  - `200 OK` (`{"message": "Email verified"}` / `"password reset email sent"` / `"password updated"`).
- **Business Rules**:
  - Duplicate email check runs across *both* `patients` and `users` tables (`Email already in use`).
  - Unverified accounts (`isActive == false`) are rejected on login with `IllegalStateException("Email not verified")` (`HTTP 403`).
  - First `ADMIN` can register without existing admin credentials; once `userRepository.existsByRole(Role.ADMIN)` is true, valid active `ADMIN` credentials are mandatory.
  - Verification token is deleted after successful verification; password reset token is deleted after reset.
- **Related API Endpoints**:
  - `POST /api/auth/register/patient`
  - `POST /api/auth/register/user`
  - `POST /api/auth/login`
  - `POST /api/auth/logout`
  - `GET /api/auth/verify-email?token=...`
  - `POST /api/auth/forgot-password`
  - `POST /api/auth/reset-password`
  - `GET /api/auth/dev/verification-token?email=...&userType=...` *(dev profile only)*
- **Possible Failure Scenarios & Observed Issues**:
  - **Resolved (`DEF-001`)**: `AuthService` previously failed with HTTP 500 `MailAuthenticationException` when SMTP failed. Fixed via `sendEmailSafely()`.
  - **Password Validation Mismatch (`DEF-004`)**: `PatientRegisterPage.tsx` validates `password.length >= 6`, whereas backend `@Size(min = 8)` rejects 6–7 char passwords with HTTP 400.
  - **Generic Login Error (`DEF-005`)**: `LoginPage.tsx` shows `"Invalid input or user type."` for all login errors including `403 Email not verified`.
  - **Duplicate `/verify-email` Call (`DEF-006`)**: React 18 `StrictMode` fires `useEffect` twice in `VerifyEmailPage.tsx`, producing a `400` console error on the second request.
  - **JWT `sub` Overwrite**: `JwtUtil.generateAccessToken()` calls `.setSubject(subject)` before `.setClaims(claims)`, leaving `claims.getSubject()` as `null`.
  - **Duplicate Frontend Route**: `App.tsx` maps `/register` twice (line 54 `RegisterPage`, line 60 `SignupPage`).

---

### Module 2: Patient Management (Staff CRUD)
- **Implementation Status**: **Implemented**
- **Purpose**: Enables laboratory staff to view, search, filter, create, edit, and delete patient records and inspect booking summary metrics.
- **Description**: `PatientController` exposes CRUD endpoints backed by `PatientService`. `getAllPatientsWithStats()` computes `totalBookings` and `lastVisit` per patient.
- **User Roles**: Intended for `ADMIN`, `LAB_TECH`, `DOCTOR` (`delete` restricted to `ADMIN`, `LAB_TECH`). *(Bug: `GET` endpoints are unprotected.)*
- **Main Functionalities**: List patients with booking count & last visit date, view single patient, create active patient (`isActive=true` immediately without email verification), update patient details, delete patient (cascades bookings/samples/payments/results).
- **Input Fields (`CreatePatientRequest` / `UpdatePatientRequest`)**: `name`, `gender` (`M`/`F`/`O`), `dateOfBirth`, `contactNumber`, `email`, `password` (create only, `@Size(min=8)`), `address`.
- **Expected Output**: `200 OK` list of `PatientSummaryResponse` or `Patient`; `201 Created`; `204 No Content` on delete; `404 Not Found` on invalid ID.
- **Business Rules**:
  - Staff-created patients are immediately marked `isActive = true`.
  - `UpdatePatientRequest` does not update password.
  - `PatientsPage.tsx` does not send `password` in `editForm` (matches `UpdatePatientRequest`).
- **Related API Endpoints**:
  - `GET /api/patients` *(missing `@PreAuthorize`)*
  - `GET /api/patients/{id}` *(missing `@PreAuthorize`)*
  - `POST /api/patients` (`@PreAuthorize("hasAnyRole('ADMIN','LAB_TECH','DOCTOR')")`)
  - `PUT /api/patients/{id}` (`@PreAuthorize("hasAnyRole('ADMIN','LAB_TECH','DOCTOR')")`)
  - `DELETE /api/patients/{id}` (`@PreAuthorize("hasAnyRole('ADMIN','LAB_TECH')")`)
- **Possible Failure Scenarios & Observed Issues**:
  - **PII Exposure (`DEF-002`)**: Unauthenticated callers and logged-in `PATIENT` users can call `GET /api/patients` and navigate to `/patients`, exposing all patients' personal data.
  - **Password History Omitted**: `PatientService.createPatient()` does not write to `password_history`.
  - **Duplicate Email on Create/Update**: No service-level duplicate email check before `save()`, causing DB unique constraint exception -> HTTP 500 instead of HTTP 400.

---

### Module 3: Patient Self-Service Portal
- **Implementation Status**: **Partially Implemented**
- **Purpose**: Gives authenticated patients a self-service portal (`/patient-client`) to view dashboard counts, track bookings and sample statuses, create new bookings, view payments/invoices, download PDF reports, and edit their profile.
- **Description**: `PatientClientController` shares `/api/patients` prefix with `PatientController` and extracts `refId` from JWT claims via `AuthHelper.getLoggedInRefId()`.
- **User Roles**: `PATIENT` (authenticated JWT with `refId`).
- **Main Functionalities**: View personal KPIs (`totalBookings`, `totalTestsCompleted`, `pendingTests`), browse bookings & sample statuses, create booking, view payment history, download PDF report/invoice, update own profile (`name`, `contactNumber`, `email`, `address`).
- **Input Fields**: Profile update (`name`, `contactNumber`, `email`, `address`); New booking (`bookingDate`, `testIds`, `notes`).
- **Expected Output**: `200 OK` with scoped `PatientDashboardDto`, `List<BookingDto>`, `List<PaymentDto>`, or `Patient`; `401 Unauthorized` if `refId` is null.
- **Business Rules**:
  - Data is filtered by `authHelper.getLoggedInRefId()` rather than client-supplied patient IDs on `/dashboard`, `/bookings`, `/payments`, `/profile`.
- **Related API Endpoints**:
  - `GET /api/patients/dashboard`
  - `GET /api/patients/bookings`
  - `GET /api/patients/payments`
  - `GET /api/patients/profile`
  - `PUT /api/patients/profile`
- **Possible Failure Scenarios**:
  - **Broken `updateBookingTests` Client Method**: `src/api/index.ts` defines `patientClientApi.updateBookingTests(bookingId, { testIds })` calling `PUT /api/patients/${bookingId}`, which hits `PatientController.update` (expects `UpdatePatientRequest`, not `testIds`).
  - **Missing `userType` Check**: `PatientClientController` only checks `refId != null` and does not verify `userType == "PATIENT"`, so a staff `USER` calling `/api/patients/profile` uses `user_id` as `patient_id`.
  - **Multi-test Booking Display**: `BookingDto.fromEntity` maps tests/samples into `BookingDto`; if multiple tests exist, edge cases need verification.

---

### Module 4: Doctor Management & Prescriptions
- **Implementation Status**: **Unimplemented** (schema/enum skeleton only)
- **Purpose**: Intended for managing doctor accounts and doctor-uploaded prescriptions linked to patients and bookings.
- **Description**: `Role.DOCTOR` exists in `com.pathlab.entity.enums.Role`, and `V1__init.sql` defines `prescriptions` (`prescription_id`, `patient_id`, `booking_id`, `doctor_name`, `prescription_url`, `notes`, `uploaded_at`) with `Prescription.java` and `PrescriptionRepository.java`. However, **no controller, service, DTO, or frontend page** exists for doctor management or prescription upload/viewing.
- **User Roles**: `DOCTOR` can authenticate via `/login` and is permitted on `@PreAuthorize("hasAnyRole('ADMIN','LAB_TECH','DOCTOR')")` endpoints in `PatientController`, `TestsController`, `BookingsController`, and `SampleController`.
- **Related API Endpoints**: None implemented.
- **Limitations**: Cannot list/manage doctors, upload prescriptions, or view a doctor-specific dashboard.

---

### Module 5: Laboratory Test Catalog & Parameters
- **Implementation Status**: **Implemented**
- **Purpose**: Maintains the laboratory's catalog of diagnostic tests, prices, sample types, and measurable sub-parameters with reference ranges.
- **Description**: `TestsController` and `TestService` manage `TestEntity` (`1:N` with `TestParameter` via `CascadeType.ALL, orphanRemoval = true`). `TestCatlog.tsx` provides public read-only browsing; `TestPage.tsx` provides staff CRUD.
- **User Roles**: Public (`GET` all tests, single test, parameters); `ADMIN`, `LAB_TECH`, `DOCTOR` (`POST`, `PUT`); `ADMIN`, `LAB_TECH` (`DELETE`).
- **Main Functionalities**: List tests, view test & parameters, create test with >=1 parameter, update test and replace parameters, delete test, search & price-range filter.
- **Input Fields (`CreateTestRequest` / `UpdateTestRequest`)**:
  - `testName` (`@NotBlank`, max 100), `description`, `sampleType` (`BLOOD`, `URINE`, `SALIVA`, `TISSUE`, `OTHER`), `price` (`@NotNull`, `> 0.0`), `parameters` (`@Size(min=1)` on create: `name` mandatory, `unit`, `refRangeMale`, `refRangeFemale`, `refRangeChild`).
- **Expected Output**: `200 OK` (`TestEntity` / `List<TestParameter>`); `201 Created`; `204 No Content`.
- **Business Rules**:
  - At least 1 parameter required on test creation.
  - `price` must be strictly greater than `0.0`.
  - Updating a test clears and replaces its existing `parameters` list when `parameters` is non-empty.
- **Related API Endpoints**:
  - `GET /api/tests`
  - `GET /api/tests/{id}`
  - `GET /api/tests/parameters/{testId}`
  - `POST /api/tests`
  - `PUT /api/tests/{id}`
  - `DELETE /api/tests/{id}`
- **Possible Failure Scenarios**:
  - Deleting a test referenced by existing `booking_tests` or `samples` may cascade or violate FK constraints depending on entity mappings.
  - Updating parameters clears and recreates `TestParameter` rows (new IDs), which can fail if `test_results` already reference old `parameter_id` values.

---

### Module 6: Test Booking Management
- **Implementation Status**: **Partially Implemented**
- **Purpose**: Allows patients and staff to schedule laboratory tests and automatically initializes downstream test, sample, and payment records.
- **Description**: Creating a booking inserts a `Booking` row, one `BookingTest` row per selected test (`interpretation = "NA"`), one `Sample` row per test (`status = COLLECTION_PENDING`), and one `Payment` row (`status = PENDING`, `amount = sum(test.price)`).
- **User Roles**: Any caller (`POST /api/bookings` and `GET /api/bookings/**` have no `@PreAuthorize`); `ADMIN`, `LAB_TECH`, `DOCTOR` for `PUT`; `ADMIN`, `LAB_TECH` for `DELETE`.
- **Main Functionalities**: Create booking with multiple tests, view all/single bookings, view tests in booking, update booking date/status/tests, delete booking.
- **Input Fields (`CreateBookingRequest` / `UpdateBookingRequest`)**: `patientId`, `bookingDate` (`LocalDate`), `status` (`PENDING`, `COMPLETED`, `CANCELLED`), `testIds` (`List<Long>`), `notes`.
- **Expected Output**: `201 Created` (`Booking` with `bookingTests`, `samples`, `payment`); `200 OK` on list/get/update; `204 No Content` on delete.
- **Business Rules**:
  - Creating a booking with tests automatically generates matching `Sample` (`COLLECTION_PENDING`) and `Payment` (`PENDING`) records.
  - `BookingService.updateBooking()` preserves existing `BookingTest.interpretation` for retained tests and initializes `"NA"` for newly added tests.
- **Related API Endpoints**:
  - `GET /api/bookings`
  - `GET /api/bookings/{id}`
  - `GET /api/bookings/{bookingId}/tests`
  - `POST /api/bookings`
  - `PUT /api/bookings/{id}`
  - `DELETE /api/bookings/{id}`
- **Possible Failure Scenarios**:
  - **Missing Bean Validation on `CreateBookingRequest`**: No `@NotNull`/`@NotEmpty` annotations; empty/null `bookingDate` or `status` hits DB `NOT NULL` -> HTTP 500 instead of HTTP 400.
  - **Update Side-Effect Gap**: `BookingService.updateBooking()` does **not** create `Sample` records for newly added tests or recalculate `Payment.amount`.
  - **`createdBy` Always Null**: `BookingService.createBooking()` never populates `Booking.createdBy` (`user_id` column).
  - **`CANCELLED` Status Hidden in UI**: `BookingStatus` enum includes `CANCELLED`, but `BookingsPage.tsx` dropdowns only show `PENDING` and `COMPLETED`.
  - **Missing RBAC on `GET`/`POST`**: `GET /api/bookings` and `POST /api/bookings` are open (`permitAll`) without `@PreAuthorize`.

---

### Module 7: Sample Collection & Tracking
- **Implementation Status**: **Implemented** (barcode generation mentioned in README is absent)
- **Purpose**: Tracks specimen lifecycle from pending collection through laboratory testing or disposal.
- **Description**: Manages `Sample` records (`COLLECTION_PENDING`, `COLLECTED`, `IN_TRANSIT`, `RECEIVED`, `TESTED`, `DISCARDED`). Samples are created automatically on booking creation and can also be created/updated manually in `SamplePage.tsx`.
- **User Roles**: Public `GET`; `ADMIN`, `LAB_TECH`, `DOCTOR` (`POST`, `PUT`); `ADMIN`, `LAB_TECH` (`DELETE`).
- **Main Functionalities**: List samples, filter by status/search, create manual sample, assign collector (`collectedBy` user ID), update sample status and notes, delete sample.
- **Input Fields (`CreateSampleRequest` / `UpdateSampleRequest`)**: `bookingId`, `testId`, `collectedBy` (User ID, optional), `status` (`SampleStatus`), `notes`.
- **Expected Output**: `200 OK` with `Sample` entity (`POST /api/samples` returns `200 OK` rather than `201 Created`).
- **Business Rules**:
  - Newly created samples always default to `SampleStatus.COLLECTION_PENDING`.
  - Updating status to `COLLECTED` automatically sets `collectedAt = LocalDateTime.now()`.
- **Related API Endpoints**:
  - `GET /api/samples`
  - `GET /api/samples/{id}`
  - `POST /api/samples`
  - `PUT /api/samples/{id}`
  - `DELETE /api/samples/{id}`
- **Possible Failure Scenarios**:
  - **No State Transition Validation**: Backend allows jumping directly between any statuses (e.g., `DISCARDED` -> `TESTED`, or `TESTED` -> `COLLECTION_PENDING`).
  - **Unvalidated User Input**: `CreateSampleRequest` has no Jakarta `@NotNull` annotations.
  - **UI Depends on `bookingsApi.getAll()`**: `SamplePage.tsx` derives samples from `bookingsApi.getAll()` rather than `samplesApi.getAll()`.

---

### Module 8: Test Result Management
- **Implementation Status**: **Partially Implemented**
- **Purpose**: Allows lab technicians/doctors to record, edit, and delete parameter-level test values and clinical interpretations per booked test.
- **Description**: `BookingResultsController` and `TestResultService` save `TestResult` rows linked to `Booking`, `TestParameter`, and `User` (`enteredBy`).
- **User Roles**: **Currently unprotected** (no `@PreAuthorize` on `BookingResultsController` and `/api/bookings/**` is `permitAll`).
- **Main Functionalities**: Save results for a test in a booking, retrieve grouped results by booking, update existing parameter results & interpretation, delete results for a test.
- **Input Fields (`SaveTestResultsRequest`)**: `enteredBy` (User ID), `interpretation`, `results` (`[{ parameterId, value }]`).
- **Expected Output**: `200 OK` with `SaveTestResultsResponse` or `BookingResultsResponse`; `204 No Content` on delete.
- **Business Rules**:
  - Saving results sets `Booking.status = COMPLETED` and updates `BookingTest.interpretation`.
  - Deleting results resets `Booking.status = PENDING` and resets `BookingTest.interpretation = "NA"`.
- **Related API Endpoints**:
  - `POST /api/bookings/{bookingId}/tests/{testId}/results`
  - `PUT /api/bookings/{bookingId}/tests/{testId}/results`
  - `GET /api/bookings/{bookingId}/results`
  - `DELETE /api/bookings/{bookingId}/tests/{testId}/results`
- **Possible Failure Scenarios**:
  - **Hardcoded `determineStatus()` Stub**: `TestResultService.determineStatus(value, parameter)` always returns `"Normal"` regardless of numeric value vs. reference range.
  - **Hardcoded `enteredBy: 1` in UI**: `ReportsPage.tsx` sends `enteredBy: 1` on create/update, which fails if user ID `1` does not exist in `users`.
  - **Missing Authorization**: Any unauthenticated caller can read, modify, or delete patient test results.

---

### Module 9: Report Generation & Delivery
- **Implementation Status**: **Partially Implemented**
- **Purpose**: Generates formatted PDF pathology laboratory reports for completed bookings.
- **Description**: `BookingResultsController.downloadResultsPdf()` fetches `BookingResultsResponse` and passes it to `PdfService.generatePdf("report.ftl", model)` using Freemarker + OpenHTML2PDF. However, the `reports` DB table (`Report.java`, `ReportRepository.java`) and frontend `reportsApi` (`/api/reports/all`, `/api/reports/{id}`) are **unconnected/unimplemented** (`ReportController` does not exist), and email delivery of reports (`templates/email/report-template.html`) is **not wired** into any service/controller.
- **User Roles**: Unauthenticated/All (`permitAll`, no `@PreAuthorize`).
- **Input Fields**: Path variable `bookingId`.
- **Expected Output**: `200 OK` with `Content-Type: application/pdf` and `Content-Disposition: attachment; filename=report_<bookingId>.pdf`.
- **Business Rules**: Report is generated dynamically on download; no record is saved to the `reports` table.
- **Related API Endpoints**:
  - `GET /api/bookings/{bookingId}/results/pdf` *(implemented)*
  - `/api/reports/**` *(referenced in frontend `src/api/index.ts`, missing on backend)*
- **Possible Failure Scenarios**:
  - Calling `reportsApi.getAll()` or `reportsApi.create()` fails (`401`/`404` since `ReportController` does not exist).
  - Downloading a report PDF for a booking with missing results or non-existent booking throws `RuntimeException` -> HTTP 500.

---

### Module 10: Payment Management & Invoicing
- **Implementation Status**: **Implemented**
- **Purpose**: Tracks offline billing per booking (`PENDING` / `PAID`) and generates downloadable PDF payment invoices.
- **Description**: A `PENDING` payment is automatically created when a booking is placed. Staff can also manually create, update (`PENDING`/`PAID`), delete payments, and download PDF invoices rendered via `invoice.ftl` and `PdfService`.
- **User Roles**: `GET`, `POST`, `PUT`, and `/invoice/pdf` have **no `@PreAuthorize`** (`permitAll`); `DELETE /api/payments/{id}` requires `ADMIN` or `LAB_TECH`.
- **Main Functionalities**: List payments, view payment details, create payment, update amount/status, delete payment, download PDF invoice.
- **Input Fields (`CreatePaymentRequest` / `UpdatePaymentRequest`)**: `bookingId`, `amount` (`BigDecimal`), `paymentStatus` (`PENDING`/`PAID`), `paidAt`.
- **Expected Output**: `200 OK` (`PaymentResponse` / PDF bytes); `201 Created`; `204 No Content` on delete.
- **Business Rules**:
  - One payment per booking (`booking_id` has `unique = true` on `Payment` JPA entity, though not in `V1__init.sql` DDL).
  - `PaymentService.createPayment` and `updatePayment` always overwrite `paidAt = LocalDateTime.now()`, even when `paymentStatus == PENDING`.
- **Related API Endpoints**:
  - `GET /api/payments`
  - `GET /api/payments/{id}`
  - `POST /api/payments`
  - `PUT /api/payments/{id}`
  - `DELETE /api/payments/{id}` (`ADMIN`, `LAB_TECH`)
  - `GET /api/payments/{id}/invoice/pdf`
- **Possible Failure Scenarios**:
  - Creating a second payment for the same booking via API bypasses frontend duplicate check and throws JPA constraint violation -> HTTP 500.
  - `paidAt` is populated even for `PENDING` payments.
  - No `@Valid` constraints (`@Positive`, `@NotNull`) on `CreatePaymentRequest` / `UpdatePaymentRequest`.

---

### Module 11: Admin Dashboard & Analytics
- **Implementation Status**: **Implemented**
- **Purpose**: Displays laboratory KPIs, monthly booking and revenue trends, test sample-type distribution, and recent activity logs to administrators.
- **Description**: `DashboardController` delegates to `DashboardService`, aggregating counts across `PatientRepository`, `BookingRepository`, `SampleRepository`, and `PaymentRepository`.
- **User Roles**: `ADMIN` only (`@PreAuthorize("hasRole('ADMIN')")` on `DashboardController`).
- **Main Functionalities**: KPI summary (`totalPatients`, `totalBookings`, `testsCompleted`, `pendingReports`, `totalRevenue`, `monthlyGrowth`), N-month booking/revenue series, test distribution percentages, recent activity timeline.
- **Input Fields**: Optional query parameters `months` (default `6`) and `limit` (default `10`).
- **Expected Output**: `200 OK` JSON DTOs (`DashboardStatsDTO`, `List<MonthlyBookingDTO>`, `List<TestDistributionDTO>`, `List<RecentActivityDTO>`).
- **Business Rules**:
  - Only `PAID` payments count toward `totalRevenue`.
  - Only `SampleStatus.TESTED` counts toward `testsCompleted`; non-`TESTED` count toward `pendingReports`.
- **Related API Endpoints**:
  - `GET /api/dashboard/stats`
  - `GET /api/dashboard/monthly-bookings?months=6`
  - `GET /api/dashboard/test-distribution`
  - `GET /api/dashboard/recent-activity?limit=10`
- **Possible Failure Scenarios & Observed Issues**:
  - **HTTP 500 on Unauthorized Role (`DEF-003`)**: When a non-`ADMIN` (`PATIENT`, `LAB_TECH`, `DOCTOR`) hits `/api/dashboard/*`, Spring Security throws `AccessDeniedException` / `AuthorizationDeniedException`, which `GlobalExceptionHandler` catches under `@ExceptionHandler(Exception.class)` and returns **HTTP 500** instead of **HTTP 403**.
  - **Hardcoded `"Report generated"` Text**: `DashboardService.getRecentActivity()` labels all `recentSamples` entries as `"Report generated for ..."` regardless of actual sample status.
  - **Frontend Sidebar Visibility**: `Sidebar.tsx` renders the `Dashboard` link for all logged-in staff (`LAB_TECH`, `DOCTOR`, `ADMIN`), causing errors when non-admin staff visit `/dashboard`.

---

### Module 12: Role-Based Access Control (RBAC) & Security
- **Implementation Status**: **Partially Implemented**
- **Purpose**: Enforces authentication via stateless JWTs and role-based endpoint/UI access across `PATIENT`, `ADMIN`, `LAB_TECH`, and `DOCTOR`.
- **Description**: `SecurityConfig` configures `JwtAuthenticationFilter` and `@EnableMethodSecurity`. Authorization relies on `@PreAuthorize` annotations on selected controller methods plus manual `AuthHelper` checks in `PatientClientController`.
- **Observed Security & RBAC Gaps**:
  1. `SecurityConfig` uses `.permitAll()` for `/api/patients/**`, `/api/bookings/**`, `/api/tests/**`, `/api/samples/**`, `/api/payments/**`, `/api/results/**`, and `/api/dashboard` (exact path without `/**`).
  2. Unprotected endpoints accessible without a token or with a `PATIENT` token include: `GET /api/patients`, `GET /api/patients/{id}`, `GET/POST /api/bookings`, `GET/POST/PUT/DELETE /api/bookings/{bookingId}/...results...`, `GET/POST/PUT /api/payments`, `GET /api/payments/{id}/invoice/pdf`.
  3. Frontend `ProtectedRoute.tsx` only checks `isAuthenticated` (`!!token`), allowing logged-in `PATIENT` users to navigate directly to `/patients`, `/bookings`, `/tests`, `/samples`, `/reports`, `/payments`, and `/dashboard`.
  4. `GlobalExceptionHandler` lacks an `AccessDeniedException` handler, converting `@PreAuthorize` denials into HTTP 500.

---

### Module 13: Audit Logging & Cloud Storage
- **Implementation Status**: **Unimplemented** (schema & dependency skeleton only)
- **Purpose**: Intended for recording user/patient audit actions (`logs` table) and storing uploaded images/prescriptions on Cloudinary (`cloudinary-http5`).
- **Description**: `LogEntry` entity, `LogEntryRepository`, `logs` table in `V1__init.sql`, and `cloudinary.*` properties in `application.properties` exist, but **zero services or controllers** write audit logs or integrate with Cloudinary.
