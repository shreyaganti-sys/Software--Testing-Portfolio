# Test Scenarios – PathLab

This document enumerates test scenarios across **all 13 modules** identified in [Module_Identification.md](../Module_Identification.md), covering positive, negative, boundary, validation, authentication, authorization, known defects, and unimplemented/partially implemented features.

---

## 1. User Registration & Authentication (Module 1 — Implemented)
- **TS-AUTH-01**: Verify public UI loading for `/signup`, `/register`, `/register/patient`, `/login`, `/forgot-password`, `/reset-password`.
- **TS-AUTH-02**: Register a new patient with valid fields when SMTP succeeds and when SMTP fails (`MailAuthenticationException` handled gracefully — regression for `DEF-001`).
- **TS-AUTH-03**: Reject patient registration with missing mandatory fields, invalid email format, invalid gender (not `M`/`F`/`O`), duplicate email across `patients`/`users`, or password `< 8` characters (covering frontend `>=6` vs. backend `>=8` mismatch `DEF-004`).
- **TS-AUTH-04**: Register staff user (`ADMIN`, `LAB_TECH`, `DOCTOR`) — first admin bootstrap vs. subsequent staff requiring active admin credentials (`400`/`403` on missing/non-admin/unverified/wrong-password admin).
- **TS-AUTH-05**: Email verification using valid token, expired token, already-used token, and missing/invalid token (including React `StrictMode` duplicate request check `DEF-006`).
- **TS-AUTH-06**: Login with verified patient/staff credentials vs. unverified account (`403 Email not verified` + UX error message check `DEF-005`), wrong password, unknown email, and mismatched `userType`.
- **TS-AUTH-07**: Logout JWT invalidation (`blacklisted_jwts`) and rejection of subsequent requests using the blacklisted token (`401`).
- **TS-AUTH-08**: Forgot-password token generation (including SMTP failure handling) and reset-password with valid, expired, and mismatched passwords.

## 2. Patient Management – Staff CRUD (Module 2 — Implemented)
- **TS-PAT-01**: List all patients with `totalBookings` and `lastVisit` summary statistics; search and filter by gender in `/patients`.
- **TS-PAT-02**: View individual patient details by valid and invalid ID (`200 OK` vs. `404 Not Found`).
- **TS-PAT-03**: Create patient as `ADMIN`/`LAB_TECH`/`DOCTOR` (`isActive=true` immediately) vs. duplicate email or missing fields.
- **TS-PAT-04**: Update patient demographic details as `ADMIN`/`LAB_TECH`/`DOCTOR` vs. non-existent patient ID (`404`).
- **TS-PAT-05**: Delete patient as `ADMIN`/`LAB_TECH` vs. unauthorized deletion by `DOCTOR` or `PATIENT`.
- **TS-PAT-06**: Security check — verify whether `GET /api/patients` and `GET /api/patients/{id}` restrict unauthenticated or `PATIENT` callers (`DEF-002`).

## 3. Patient Self-Service Portal (Module 3 — Partially Implemented)
- **TS-PORTAL-01**: Patient Dashboard KPIs (`totalBookings`, `totalTestsCompleted`, `pendingTests`) load scoped to logged-in patient `refId`.
- **TS-PORTAL-02**: Patient views personal `My Bookings` and `Payment History` tables and searches bookings.
- **TS-PORTAL-03**: Patient creates a new booking from `New Booking` modal with valid date/tests vs. empty tests.
- **TS-PORTAL-04**: Patient views and updates profile (`name`, `contactNumber`, `address`) via `PUT /api/patients/profile`.
- **TS-PORTAL-05**: Unauthenticated request to `/api/patients/{dashboard,bookings,payments,profile}` returns `401 Unauthorized`.
- **TS-PORTAL-06**: Known incomplete check — inspect behavior when staff `USER` calls `/api/patients/profile` (`userType` not verified) or frontend invokes `patientClientApi.updateBookingTests`.

## 4. Doctor Management & Prescriptions (Module 4 — Unimplemented)
- **TS-DOC-01**: Verify absence of `/api/doctors`, `/api/prescriptions`, and Doctor Management UI pages (confirm `401`/`404` and document as unimplemented scope).
- **TS-DOC-02**: Verify `DOCTOR` role permissions where implemented (`@PreAuthorize` allows `POST/PUT` on patients/tests/bookings/samples, denies `DELETE` and `/api/dashboard/**`).

## 5. Laboratory Test Catalog & Parameters (Module 5 — Implemented)
- **TS-TEST-01**: Publicly view tests on `/test-catalog` and via `GET /api/tests` and `GET /api/tests/parameters/{testId}`.
- **TS-TEST-02**: Create a new test with sample type (`BLOOD`/`URINE`/`SALIVA`/`TISSUE`/`OTHER`), positive price, and >=1 parameter (`ADMIN`/`LAB_TECH`/`DOCTOR`).
- **TS-TEST-03**: Reject test creation with blank `testName`, `price <= 0`, invalid `sampleType`, or `0` parameters.
- **TS-TEST-04**: Update existing test metadata and parameter list; verify search and price filters (`<500`, `500-1000`, `>1000`).
- **TS-TEST-05**: Delete test (`ADMIN`/`LAB_TECH` allowed; `DOCTOR` denied) and verify non-existent test ID returns `404`.

## 6. Test Booking Management (Module 6 — Partially Implemented)
- **TS-BOOK-01**: Create booking with valid `patientId`, `bookingDate`, `status`, and `testIds` -> verify automatic creation of `BookingTest`, `Sample` (`COLLECTION_PENDING`), and `Payment` (`PENDING`, amount = sum of test prices).
- **TS-BOOK-02**: Negative booking creation — invalid `patientId`, null `bookingDate`/`status` (missing DTO validation -> HTTP 500), empty `testIds`.
- **TS-BOOK-03**: Update booking date, status, and tests -> verify `BookingTest` preservation and check partial implementation gap (newly added tests lack `Sample` creation and `Payment.amount` recalculation).
- **TS-BOOK-04**: View booking details & booked tests (`GET /api/bookings/{id}/tests`) and delete booking (`ADMIN`/`LAB_TECH`).
- **TS-BOOK-05**: Verify UI status options vs. backend `BookingStatus.CANCELLED` (omitted in `BookingsPage.tsx` dropdowns).

## 7. Sample Collection & Tracking (Module 7 — Implemented)
- **TS-SAMP-01**: Verify samples auto-created in `COLLECTION_PENDING` upon booking creation; filter and search in `/samples`.
- **TS-SAMP-02**: Update sample status across lifecycle (`COLLECTION_PENDING` -> `COLLECTED` [updates `collectedAt`] -> `IN_TRANSIT` -> `RECEIVED` -> `TESTED` / `DISCARDED`) and assign `collectedBy` user ID.
- **TS-SAMP-03**: Negative sample tests — invalid `bookingId`/`testId`/`collectedBy` user ID, invalid status transition (e.g., `DISCARDED` -> `TESTED` accepted due to missing transition guard).
- **TS-SAMP-04**: Create manual sample (`POST /api/samples`) and delete sample (`DELETE /api/samples/{id}`).

## 8. Test Result Management (Module 8 — Partially Implemented)
- **TS-RES-01**: Save parameter-level results and interpretation for a booked test -> verify `Booking.status` automatically updates to `COMPLETED`.
- **TS-RES-02**: Retrieve grouped results (`GET /api/bookings/{bookingId}/results`) and verify `determineStatus()` stub always returns `"Normal"` even for out-of-range numeric values.
- **TS-RES-03**: Update existing test results (`PUT /api/bookings/{bookingId}/tests/{testId}/results`) and delete test results (`DELETE` resets `Booking.status` to `PENDING` and `interpretation` to `"NA"`).
- **TS-RES-04**: Negative result entry — invalid `bookingId`, test not part of booking, invalid `enteredBy` user ID (including hardcoded `enteredBy: 1` risk in `ReportsPage.tsx`), or missing authorization check on `BookingResultsController`.

## 9. Report Generation & Delivery (Module 9 — Partially Implemented)
- **TS-REP-01**: Download generated PDF laboratory report via `GET /api/bookings/{bookingId}/results/pdf` (`Content-Type: application/pdf`, valid `%PDF` bytes).
- **TS-REP-02**: Negative PDF report generation for non-existent booking ID (`HTTP 500`).
- **TS-REP-03**: Verify unimplemented persistent reports (`reports` table stays empty; `/api/reports/all` used by frontend `reportsApi` is absent on backend).

## 10. Payment Management & Invoicing (Module 10 — Implemented)
- **TS-PAY-01**: Verify automatic `PENDING` payment created on booking; view and filter payments in `/payments`.
- **TS-PAY-02**: Update payment status from `PENDING` to `PAID` and modify amount (`PUT /api/payments/{id}`).
- **TS-PAY-03**: Create manual payment (`POST /api/payments`) -> verify duplicate `bookingId` fails in UI vs. DB unique constraint error (`HTTP 500`) via API, and observe `paidAt` set even when `status = PENDING`.
- **TS-PAY-04**: Download PDF invoice (`GET /api/payments/{id}/invoice/pdf`) and delete payment (`ADMIN`/`LAB_TECH`).

## 11. Admin Dashboard & Analytics (Module 11 — Implemented)
- **TS-DASH-01**: As `ADMIN`, retrieve `/api/dashboard/stats`, `/monthly-bookings?months=6`, `/test-distribution`, `/recent-activity?limit=10` and verify chart/KPI rendering on `/dashboard`.
- **TS-DASH-02**: As non-`ADMIN` (`PATIENT`, `LAB_TECH`, `DOCTOR`) or anonymous user, request `/api/dashboard/*` -> verify rejection and check `GlobalExceptionHandler` defect returning `HTTP 500` instead of `403` (`DEF-003`).
- **TS-DASH-03**: Boundary check on `months` (`0`, `1`, `12`) and `limit` (`0`, `1`, `10`) query parameters.

## 12. Role-Based Access Control (Module 12 — Partially Implemented)
- **TS-RBAC-01**: Verify JWT rejection when missing, malformed, expired, or blacklisted (`logout`).
- **TS-RBAC-02**: Cross-role frontend navigation: logged-in `PATIENT` accessing `/patients`, `/bookings`, `/tests`, `/samples`, `/reports`, `/payments`, `/dashboard` (`ProtectedRoute` lacks role checks -> `DEF-002`).
- **TS-RBAC-03**: Cross-role API authorization matrix across `@PreAuthorize` endpoints vs. unprotected `.permitAll()` endpoints (`GET /api/patients`, `POST /api/bookings`, `/api/bookings/*/results/**`, `POST/PUT /api/payments`).

## 13. Audit Logging & Cloud Storage (Module 13 — Unimplemented)
- **TS-LOG-01**: Verify `logs` table receives zero rows during normal auth/booking/result/payment operations (confirming `LogEntryRepository` is unused) and no Cloudinary network/upload endpoints exist.
