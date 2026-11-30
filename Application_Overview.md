# Application Overview – PathLab (Pathology Laboratory Management System)

## 1. Application Introduction

**PathLab** (branded in the UI as **PathLab Pro**) is a full-stack Pathology Laboratory Information Management System (LIMS) cloned from `https://github.com/mohammadumar-dev/pathlab`. It provides a web-based platform for patients and laboratory staff (`ADMIN`, `LAB_TECH`, `DOCTOR`) to manage diagnostic test catalogs, test bookings, specimen/sample collection tracking, parametric test result recording, PDF report and invoice generation, offline payment tracking, and administrative analytics.

---

## 2. Purpose of the Application

PathLab is designed to digitize and streamline end-to-end pathology laboratory workflows:
- **Patients** can self-register, verify their email, log in to a dedicated patient portal, browse available laboratory tests, book tests, monitor sample/test statuses, view payment history, and download PDF reports and payment invoices.
- **Laboratory Staff (`ADMIN`, `LAB_TECH`, `DOCTOR`)** can manage patient records, configure lab tests and their reference parameters, manage bookings, track sample lifecycle states, enter and update test results, record offline payments, and monitor laboratory KPIs on an administrative dashboard.

---

## 3. Technologies Used

### Backend (`app/pathlab-backend`)
| Category | Technology / Library | Version / Details (from `pom.xml` & config) |
|---|---|---|
| Language & Runtime | Java | Java 21 |
| Framework | Spring Boot (`spring-boot-starter-parent`) | 3.5.5 |
| Web / REST | `spring-boot-starter-web` | Spring MVC REST controllers |
| Security & Auth | `spring-boot-starter-security`, `io.jsonwebtoken:jjwt-*` | Stateless JWT (HS256, `jjwt` 0.11.5), BCrypt password hashing, token blacklist table |
| Data Access / ORM | `spring-boot-starter-data-jpa` | Hibernate ORM + JPA AttributeConverters |
| Database | PostgreSQL (`org.postgresql:postgresql`) | PostgreSQL relational database |
| DB Migrations | `org.flywaydb:flyway-core`, `flyway-database-postgresql` | Versioned SQL migration (`V1__init.sql`) |
| Validation | `spring-boot-starter-validation` | Jakarta Bean Validation (`@Valid`, `@NotBlank`, `@Email`, `@Size`, `@Pattern`) |
| PDF Generation | `com.openhtmltopdf:openhtmltopdf-pdfbox` (1.0.10) + `freemarker` | HTML-to-PDF rendering using `.ftl` templates (`report.ftl`, `invoice.ftl`) |
| Email | `spring-boot-starter-mail` | SMTP via `smtp.gmail.com:587` (HTML verification/reset emails) |
| Caching / Cloud SDK | `caffeine` (3.1.8), `cloudinary-http5` (2.0.0) | Declared in `pom.xml` (Cloudinary config in `application.properties`; no active Cloudinary/Cache service implemented yet) |
| Build & Utilities | Apache Maven, Lombok, Spring Boot Test / JUnit 5 | `pom.xml` |

### Frontend (`app/pathlab-frontend`)
| Category | Technology / Library | Version / Details (from `package.json`) |
|---|---|---|
| Library & Language | React + TypeScript | React `^18.3.1`, TypeScript `^5.5.3` |
| Build Tool | Vite | `^7.1.2` (default port `5173`) |
| Routing | `react-router-dom` | `^7.8.0` |
| Styling & UI | Tailwind CSS (`^3.4.13`), Radix UI primitives, `lucide-react` (`^0.539.0`), `framer-motion` (`^12.23.12`) | Accessible dialogs, tables, badges, selects, dark/light theme |
| Forms & Validation | `react-hook-form`, `zod`, custom React state validation | Client-side validation on auth/register forms |
| Charts & Visualization | `recharts` (`^3.1.2`) | Bar, Line, and Pie charts on staff Dashboard |
| Notifications | `sonner` (`^1.5.0`) + custom `use-toast` | Toast alerts |
| HTTP Client | Native `fetch` wrapped by `ApiClient` (`src/api/index.ts`) and `TestApiClient` (`src/api/tests.ts`) | Bearer JWT attached from `sessionStorage.getItem('auth_token')` |

---

## 4. System Architecture

PathLab follows a **decoupled client-server 3-tier architecture**:

```text
┌───────────────────────────────────────────────────────────────────┐
│                React + TypeScript SPA (Vite :5173)                │
│  Pages (Landing, Auth, Staff Portal, Patient Portal)              │
│    → Contexts (AuthContext, ThemeContext)                         │
│    → API Clients (src/api/index.ts, src/api/tests.ts)             │
└───────────────────────────────┬───────────────────────────────────┘
                                │ HTTP / REST (JSON & PDF bytes)
                                │ Authorization: Bearer <JWT>
┌───────────────────────────────▼───────────────────────────────────┐
│              Spring Boot REST Backend (Tomcat :8080)              │
│  Security Filter Chain (JwtAuthenticationFilter + @PreAuthorize)  │
│    → Controllers (/api/auth, /api/patients, /api/tests,           │
│                   /api/bookings, /api/samples, /api/payments,     │
│                   /api/dashboard)                                 │
│    → Services (Business Logic, PDF via Freemarker+OpenHTML2PDF)   │
│    → Spring Data JPA Repositories                                 │
└───────────────────────────────┬───────────────────────────────────┘
                                │ JDBC (PostgreSQL Driver)
┌───────────────────────────────▼───────────────────────────────────┐
│                PostgreSQL Database (:5432/pathlab)                │
│  Managed by Flyway (V1__init.sql) – 16 relational tables          │
└───────────────────────────────────────────────────────────────────┘
```

### Key Architectural Observations from Source Code Inspection
1. **Hardcoded Production API URL in Frontend**: In `src/api/index.ts`, `API_BASE_URL` is hardcoded to `https://pathology-lab-backend-new.onrender.com/api` instead of reading `import.meta.env.VITE_API_BASE_URL`. Local execution requires pointing this to `http://localhost:8080/api`.
2. **SMTP Required Property Without Default**: `application.properties` defines `spring.mail.username=${MAIL_USERNAME}` and `spring.mail.password=${MAIL_PASSWORD}` with no fallback defaults, causing Spring Boot startup failure if those environment variables are not supplied.
3. **Security Configuration vs. Method-Level Security**: `SecurityConfig.java` enables `@EnableMethodSecurity`, yet permits `/api/auth/**`, `/api/tests/**`, `/api/patients/**`, `/api/bookings/**`, `/api/samples/**`, `/api/payments/**`, `/api/results/**`, and `/api/dashboard` via `.permitAll()`, leaving several GET/POST/PUT/DELETE endpoints (especially in `BookingResultsController`, `BookingsController`, `PatientController`, `PaymentController`) without `@PreAuthorize` protection.
4. **JWT Subject Claim Bug**: `JwtUtil.generateAccessToken(subject, claims)` calls `.setSubject(subject)` *before* `.setClaims(claims)`, which overwrites the `sub` claim in JJWT 0.11.5, leaving `claims.getSubject()` as `null` in `JwtAuthenticationFilter`.

---

## 5. Frontend and Backend Details

### Backend (`app/pathlab-backend/src/main/java/com/pathlab`)
- **Config (`config/`)**: `SecurityConfig`, `CorsConfig` (allows `*` origin patterns, `GET/POST/PUT/DELETE/OPTIONS`, `allowCredentials=true`), `FreemarkerConfig` (`pdfFreemarkerConfig` bean), `WebConfig`.
- **Controllers (`controller/`)**:
  - `AuthController` (`/api/auth`)
  - `PatientController` (`/api/patients`)
  - `PatientClientController` (`/api/patients/dashboard`, `/bookings`, `/payments`, `/profile`)
  - `TestsController` (`/api/tests`)
  - `BookingsController` (`/api/bookings`)
  - `SampleController` (`/api/samples`)
  - `BookingResultsController` (`/api/bookings/{bookingId}/...results...`)
  - `PaymentController` (`/api/payments`)
  - `DashboardController` (`/api/dashboard`)
- **Services (`service/`)**: `AuthService`, `AuthHelper`, `PatientService`, `TestService`, `BookingService`, `SampleService`, `TestResultService`, `PaymentService`, `DashboardService`, `EmailService`, `PdfService`.
- **Security & Exceptions**: `JwtAuthenticationFilter`, `JwtUtil`, `GlobalExceptionHandler`.

### Frontend (`app/pathlab-frontend/src`)
- **Public Routes**: `/` (`LandingPage`), `/test-catalog` (`TestCatlog`), `/login` (`LoginPage`), `/signup` (`SignupPage`), `/register` (`RegisterPage` — note duplicate `/register` route mapped to `SignupPage` on line 60 of `App.tsx`), `/register/patient` (`PatientRegisterPage`), `/verify-email` (`VerifyEmailPage`), `/forgot-password` (`ForgotPasswordPage`), `/reset-password` (`ResetPasswordPage`).
- **Protected Staff Routes** (wrapped in `ProtectedRoute` + `DashboardLayout`): `/dashboard`, `/bookings`, `/patients`, `/tests`, `/samples`, `/reports`, `/payments`.
- **Protected Patient Route**: `/patient-client` (`PatientClientPage` with Dashboard, My Bookings, New Booking, Payments, Profile tabs).

---

## 6. Database Structure

Defined in `src/main/resources/db/migration/V1__init.sql` (16 tables):
1. `patients`: `patient_id`, `name`, `gender` (`M`/`F`/`O`), `date_of_birth`, `contact_number`, `email` (unique), `password`, `address`, `is_active`, `created_at`.
2. `users`: `user_id`, `name`, `email` (unique), `role` (`admin`, `lab_tech`, `doctor`), `password`, `is_active`, `created_at`.
3. `tests`: `test_id`, `test_name`, `description`, `sample_type` (`blood`, `urine`, `saliva`, `tissue`, `other`), `price`.
4. `test_parameters`: `parameter_id`, `test_id` (FK -> `tests`), `name`, `unit`, `ref_range_male`, `ref_range_female`, `ref_range_child`.
5. `bookings`: `booking_id`, `patient_id` (FK -> `patients`), `user_id` (FK -> `users`), `booking_date`, `status` (`pending`, `completed`, `cancelled`), `created_at`.
6. `booking_tests`: `id`, `booking_id` (FK -> `bookings`), `test_id` (FK -> `tests`), `interpretation` (default `'NA'`), unique `(booking_id, test_id)`.
7. `samples`: `sample_id`, `booking_id` (FK -> `bookings`), `test_id` (FK -> `tests`), `collected_at`, `collected_by` (FK -> `users`), `status` (`collection_pending`, `collected`, `in_transit`, `received`, `tested`, `discarded`), `notes`.
8. `test_results`: `result_id`, `booking_id` (FK -> `bookings`), `parameter_id` (FK -> `test_parameters`), `value`, `user_id` (FK -> `users`), `created_at`.
9. `reports`: `report_id`, `booking_id` (unique FK -> `bookings`), `user_id`, `report_file`, `generated_at` *(entity/repo exist; no controller/service uses it)*.
10. `payments`: `payment_id`, `booking_id` (FK -> `bookings`, unique in JPA), `amount`, `status` (`paid`, `pending`), `paid_at`.
11. `logs`: `log_id`, `user_id`, `patient_id`, `action`, `created_at` *(entity/repo exist; unused)*.
12. `prescriptions`: `prescription_id`, `patient_id`, `booking_id`, `doctor_name`, `prescription_url`, `notes`, `uploaded_at` *(entity/repo exist; unused)*.
13. `password_history`: `id`, `user_type` (`patient`/`user`), `ref_id`, `password`, `change_date`, `created_at`.
14. `password_reset_tokens`: `id`, `token`, `user_type`, `ref_id`, `expiry_date`.
15. `email_verification_tokens`: `id`, `token`, `user_type`, `ref_id`, `expiry_date`.
16. `blacklisted_jwts`: `id`, `token`, `expiry_at`, `created_at`.

---

## 7. User Roles

| Role / UserType | Database Table | JWT `roles` Claim | Access & Capabilities |
|---|---|---|---|
| `PATIENT` | `patients` | `ROLE_PATIENT` | Self-registration, email verification, password reset, patient portal (`/patient-client`), create bookings, view own bookings/payments/profile, download PDF reports & invoices. |
| `ADMIN` | `users` (`admin`) | `ROLE_ADMIN` | Full staff portal access including `/api/dashboard/*` analytics, user creation authorization, patient/test/booking/sample/result/payment CRUD and deletions. |
| `LAB_TECH` | `users` (`lab_tech`) | `ROLE_LAB_TECH` | Staff portal access to manage patients, tests, bookings, sample collection status updates, test result entry, and payment deletions; blocked from `/api/dashboard/*` (`ADMIN` only). |
| `DOCTOR` | `users` (`doctor`) | `ROLE_DOCTOR` | Can create/update patients, tests, bookings, and samples; blocked from DELETE operations on patients/bookings/tests/samples/payments and blocked from `/api/dashboard/*`. |

---

## 8. Application Modules

### Implemented Modules
1. **Authentication & Authorization** (`AuthController`, `AuthService`, `JwtAuthenticationFilter`, `SecurityConfig`)
2. **Patient Management** (`PatientController`, `PatientService`, `PatientsPage`)
3. **Patient Self-Service Portal** (`PatientClientController`, `PatientClientPage`)
4. **Laboratory Test Catalog & Parameters** (`TestsController`, `TestService`, `TestPage`, `TestCatlog`)
5. **Test Booking Management** (`BookingsController`, `BookingService`, `BookingsPage`)
6. **Sample Collection & Tracking** (`SampleController`, `SampleService`, `SamplePage`)
7. **Test Result & PDF Report Generation** (`BookingResultsController`, `TestResultService`, `PdfService`, `ReportsPage`)
8. **Offline Payment & Invoice Generation** (`PaymentController`, `PaymentService`, `PaymentsPage`)
9. **Admin Analytics Dashboard** (`DashboardController`, `DashboardService`, `Dashboard`)

### Incomplete / Unimplemented Features Identified in Code
- **Doctor Management Module**: `DOCTOR` exists as a `Role` enum value, and a `prescriptions` table/entity exists, but there is no dedicated Doctor management controller, UI page, or prescription upload controller.
- **Persistent Report Storage & `reportsApi`**: `Report` entity and `reports` table exist, and `src/api/index.ts` defines `reportsApi` (`/api/reports/all`, `/api/reports/{id}`), but no `ReportController` exists; reports are generated dynamically on `/api/bookings/{bookingId}/results/pdf`.
- **Automated Reference-Range Status Evaluation**: `TestResultService.determineStatus()` is a stub that always returns `"Normal"`.
- **Cloudinary Image/Prescription Upload & Audit Logs**: `cloudinary-http5` dependency and `LogEntry`/`Prescription` entities exist, but no controllers/services implement them.
- **Role-Aware Staff UI**: Frontend `Sidebar.tsx` displays all staff links (including Dashboard) to all staff users (`LAB_TECH`, `DOCTOR`, `ADMIN`) regardless of role; `ReportsPage.tsx` hardcodes `enteredBy: 1`.
- **Booking Update Side-Effects**: `BookingService.updateBooking()` updates `booking_tests` without creating `Sample` rows for newly added tests or recalculating `Payment.amount`.

---

## 9. Main Functionalities

- Account registration (Patient & Staff with admin bootstrap/authorization), email token verification, JWT login/logout with token blacklisting, forgot/reset password with password history.
- Patient CRUD with booking statistics (`totalBookings`, `lastVisit`).
- Test CRUD with multi-parameter definitions and gender/child reference ranges.
- Booking creation that automatically generates `BookingTest` rows, `Sample` records (`COLLECTION_PENDING`), and a `Payment` record (`PENDING`, summed from test prices).
- Sample tracking across 6 lifecycle states (`COLLECTION_PENDING` → `COLLECTED` → `IN_TRANSIT` → `RECEIVED` → `TESTED` / `DISCARDED`).
- Parameter-level result entry/update/deletion (saving results automatically sets booking status to `COMPLETED`; deleting resets it to `PENDING`).
- Freemarker + OpenHTML2PDF generation of downloadable Lab Reports and Payment Invoices.
- Admin dashboard KPIs, 6-month booking/revenue charts, sample-type distribution, and recent activity feed.

---

## 10. Important API Endpoints

| Module | Method & Endpoint | Description |
|---|---|---|
| Auth | `POST /api/auth/register/patient` | Register patient & create verification token |
| Auth | `POST /api/auth/register/user` | Register staff (`ADMIN`, `LAB_TECH`, `DOCTOR`) |
| Auth | `POST /api/auth/login` | Authenticate (`PATIENT` or `USER`) and issue JWT |
| Auth | `POST /api/auth/logout` | Blacklist Bearer JWT |
| Auth | `GET /api/auth/verify-email?token=...` | Activate account via email token |
| Auth | `POST /api/auth/forgot-password` / `reset-password` | Generate/consume password reset token |
| Patients | `GET/POST /api/patients`, `GET/PUT/DELETE /api/patients/{id}` | Staff patient CRUD |
| Patient Portal | `GET /api/patients/{dashboard,bookings,payments,profile}`, `PUT /api/patients/profile` | Logged-in patient self-service endpoints |
| Tests | `GET/POST /api/tests`, `GET/PUT/DELETE /api/tests/{id}`, `GET /api/tests/parameters/{testId}` | Test catalog & parameter management |
| Bookings | `GET/POST /api/bookings`, `GET/PUT/DELETE /api/bookings/{id}`, `GET /api/bookings/{id}/tests` | Booking CRUD & booked tests |
| Samples | `GET/POST /api/samples`, `GET/PUT/DELETE /api/samples/{id}` | Sample tracking & status updates |
| Results & Reports | `POST/PUT/DELETE /api/bookings/{bookingId}/tests/{testId}/results`, `GET /api/bookings/{bookingId}/results`, `GET /api/bookings/{bookingId}/results/pdf` | Test result CRUD & PDF report download |
| Payments | `GET/POST /api/payments`, `GET/PUT/DELETE /api/payments/{id}`, `GET /api/payments/{id}/invoice/pdf` | Payment CRUD & PDF invoice download |
| Dashboard | `GET /api/dashboard/{stats,monthly-bookings,test-distribution,recent-activity}` | Admin-only analytics endpoints |

---

## 11. Application Workflow

1. **Onboarding**: First `ADMIN` user registers via `/register` (no admin credentials required if no admin exists yet) and verifies email; patients register via `/register/patient` and verify email.
2. **Test Catalog Setup**: Staff (`ADMIN`/`LAB_TECH`/`DOCTOR`) creates tests with sample types, prices, and reference parameters in `/tests`.
3. **Booking Creation**: Either a patient (via `/patient-client`) or staff (via `/bookings`) creates a booking for one or more tests. The backend automatically creates `BookingTest`, `Sample` (`COLLECTION_PENDING`), and `Payment` (`PENDING`) records.
4. **Sample Processing**: Lab staff updates sample status through collection and laboratory testing stages in `/samples`.
5. **Result Entry & Reporting**: Lab staff enters parameter values and interpretation in `/reports` (marking the booking `COMPLETED`), then views or downloads the generated PDF report.
6. **Payment Settlement**: Staff updates payment status from `PENDING` to `PAID` in `/payments`; both staff and patients can download the PDF invoice.
7. **Monitoring**: `ADMIN` views aggregate statistics, monthly trends, test distribution, and recent activities on `/dashboard`.

---

## 12. Local Setup & Live Verification Notes

- **Local Environment Configuration**:
  - Frontend `src/api/index.ts` updated to use `import.meta.env.VITE_API_BASE_URL || "http://localhost:8080/api"` with `.env.local` (excluded from Git via `.gitignore`).
  - Backend connected to existing PostgreSQL 19 database `pathlab_db` on `localhost:5432` with Flyway migration `V1__init.sql` validated.
  - Resolved HTTP 500 on registration/password reset when SMTP fails by handling `MailAuthenticationException` / `MailException` in `AuthService.sendEmailSafely()`, keeping accounts `isActive = false` until verified.
  - Added `dev`/`local`-profile-only endpoint `GET /api/auth/dev/verification-token` (`DevAuthToolsController`) and `application-dev.properties` so local verification tokens can be inspected without disabling email verification or exposing tokens in production.
- **Additional Runtime Findings from Browser Verification (Chrome / Selenium 4.54.0)**:
  - `PatientRegisterPage.tsx` enforces a minimum password length of 6 characters while `RegisterPatientRequest.java` enforces `@Size(min = 8)`, causing HTTP 400 on 6–7 character passwords.
  - `LoginPage.tsx` displays `"Invalid input or user type."` for all login errors including `403 Email not verified`.
  - `VerifyEmailPage.tsx` triggers `GET /api/auth/verify-email` twice under React 18 `StrictMode`, producing a console HTTP 400 on the second call after the first consumes the token.
  - `ProtectedRoute.tsx` checks authentication (`!!token`) without role/userType checks, and `GET /api/patients` is `permitAll()`, allowing an authenticated `PATIENT` navigating to `/patients` to view other patients' records.
  - `GlobalExceptionHandler.java` catches `AccessDeniedException` / `AuthorizationDeniedException` via `@ExceptionHandler(Exception.class)`, returning `HTTP 500` instead of `HTTP 403` when a `PATIENT` requests `/api/dashboard/*`.

