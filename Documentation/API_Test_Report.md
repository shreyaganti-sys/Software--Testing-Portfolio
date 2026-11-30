# API Testing Report – PathLab

| Field | Details |
|---|---|
| **Base URL** | `http://localhost:8080/api` (Spring Boot 3.5.5, `--spring.profiles.active=dev`) |
| **Artifacts** | [PathLab_API_Tests.postman_collection.json](../Test-Evidence/PathLab_API_Tests.postman_collection.json), [run_staff_and_rbac_api_tests.py](../Test-Evidence/run_staff_and_rbac_api_tests.py), [staff_rbac_api_results.json](../Test-Evidence/staff_rbac_api_results.json) |
| **Total API Calls Logged in Phase 5** | **81 API requests** (`25` non-staff/auth checks in `run_api_tests_phase5.py` + `56` staff/RBAC/workflow checks in `staff_rbac_api_results.json`) |

---

## 1. Postman Collection Overview
A reusable Postman Collection v2.1 (`PathLab_API_Tests.postman_collection.json`) was created covering 5 folders:
1. `Auth & Verification` (Register Patient, Duplicate Email, Dev-Only Verification Token, Verify Email, Login Patient, Login Staff, Forgot Password, Logout)
2. `Patients & Patient Portal` (`GET /patients`, `/patients/dashboard`, `/patients/profile`)
3. `Lab Test Catalog` (`GET /tests`, `POST /tests`, `GET /tests/parameters/{testId}`)
4. `Bookings, Samples, Results & Reports` (`POST /bookings`, `PUT /samples/{id}`, `POST /bookings/{id}/tests/{testId}/results`, `GET /results`, `GET /results/pdf`)
5. `Payments & Admin Dashboard` (`GET /payments`, `PUT /payments/{id}`, `GET /payments/{id}/invoice/pdf`, `GET /dashboard/stats` as `ADMIN` and `PATIENT`)

*(Note: Newman CLI was not installed; equivalent automated HTTP requests were executed via Python `urllib` scripts and all HTTP status codes and payloads were recorded verbatim.)*

---

## 2. Summary of API Execution Results

### 2.1 Non-Staff & Auth API Checks (`25` requests — `run_api_tests_phase5.py`)
| Endpoint Group | Requests | Key Observed HTTP Statuses & Findings |
|---|---:|---|
| Registration & Validation (`/auth/register/patient`) | 5 | Duplicate email -> `400`; invalid gender/null DOB -> `400`; password len `7` -> `400`, len `8` -> `201` (even with SMTP off), len `256` -> `400` |
| Auth & Recovery (`/auth/login`, `/verify-email`, `/forgot-password`, `/reset-password`) | 5 | Bad creds -> `400`; bad verify token -> `400`; forgot-password -> `200` (SMTP failure tolerated); bad reset token -> `400` |
| Patients & Portal (`/patients/{id}`, `/dashboard`, `/profile`) | 4 | `GET /patients/8` -> `200`, `/patients/999999` -> `404`; unauthenticated `/patients/dashboard` & `/profile` -> `401` |
| Booking Validation (`POST /bookings`) | 2 | Bad `patientId=999999` -> **`500`**; `bookingDate=null` -> **`500`** (`DEF-007`) |
| Unimplemented Endpoints (`/reports/all`, `/doctors`, `/prescriptions`, `/logs`) | 4 | All returned `403` via Spring Security `.anyRequest().authenticated()` |
| Anonymous `permitAll` Endpoints (`/patients`, `/bookings`, `/payments`, `/samples`, `/bookings/999/results`) | 5 | First 4 returned **`200 OK`** without JWT (`DEF-002`); `/bookings/999/results` bypassed auth and threw `500 Booking not found` |

### 2.2 Staff, RBAC & End-to-End Workflow Checks (`56` requests — `staff_rbac_api_results.json`)
- **All 4 Role Logins (`POST /api/auth/login`)**: `ADMIN`, `LAB_TECH`, `DOCTOR`, `PATIENT` all returned `200 OK` with Bearer JWTs.
- **Staff Registration Rules (`POST /api/auth/register/user`)**: Cross-table duplicate email -> `400`; missing admin creds -> `400`; non-admin (`LAB_TECH`) authorizer -> `400`.
- **Patient & Test Catalog CRUD**:
  - `LAB_TECH` created patient `14` (`201`); `DOCTOR` updated (`200`); `ADMIN` deleted (`204`); `GET` -> `404`.
  - `ADMIN` created `CBC` (`201`, `450.0`); `LAB_TECH` created `Lipid Profile` (`201`, `600.0`) and invalid test rejected (`400`); `DOCTOR` updated `CBC` (`200`); `ADMIN` deleted disposable test `3` (`204`).
  - `DOCTOR` `DELETE` attempts on patient `14`, test `3`, and payment `1` all returned **`500 Access Denied`** instead of `403` (`DEF-003`).
- **Booking -> Sample -> Result -> Report -> Payment Pipeline**:
  - `PATIENT` created `bookingId=1` (`201`) -> auto-created `Sample 1` (`COLLECTION_PENDING`) & `Payment 1` (`500.0`, `PENDING`).
  - `LAB_TECH` updated `bookingId=1` adding `Lipid Profile` (`200`), **but `samples` stayed `1` and `payment` stayed `500.0` (`DEF-008`)**.
  - `LAB_TECH` transitioned `Sample 1` through `COLLECTED`->`IN_TRANSIT`->`RECEIVED`->`TESTED` (`200`), and transitioned `Sample 2` `DISCARDED`->`TESTED` (`200`, missing guard `DEF-009`).
  - `LAB_TECH` saved out-of-range `Hemoglobin="25.0"` (`200`), **`GET /bookings/1/results` returned `status="Normal"` (`DEF-010`)**, and `GET /bookings/1/results/pdf` returned `200 application/pdf` (`3312` bytes, `%PDF-1.4`).
  - `ADMIN` marked `Payment 1` `PAID` (`200`) and downloaded invoice PDF (`200 application/pdf`, `2279` bytes, `%PDF-1.4`).
  - **Duplicate Payment Creation (`TC-PAY-02`)**: `POST /payments` for `bookingId=1` returned **`201 Created`** (`id=2`), corrupting `@OneToOne` queries (`GET /bookings`, `/payments`, `/samples`, `/dashboard/recent-activity`, `/bookings/1/results` all failed with `HTTP 500 More than one row with the given identifier was found: 1, for class: com.pathlab.entity.Payment` — **`DEF-011`**).
  - **Unprotected Write Check**: `PATIENT` calling `PUT /payments/1` succeeded with **`200 OK`** (`DEF-002`).
