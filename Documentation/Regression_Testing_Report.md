# Regression Testing Report – PathLab

| Field | Details |
|---|---|
| **Regression Scope** | Verification of `DEF-001` fix (SMTP failure tolerance + `dev` token retrieval) and stability checks on registration, auth recovery, and known open defects |
| **Execution Dates** | 2026-11-28 to 2026-11-30 |
| **Tools Used** | JUnit 5 + Mockito (`mvn test`), Live REST API scripts (`run_api_tests_phase5.py`, `run_staff_and_rbac_api_tests.py`), Selenium Chrome (`verify_additional_ui_and_regression.py`) |

---

## 1. `DEF-001` Fix Regression Matrix (Multi-Layer Verification)

| Regression ID | Layer | Description & Exact Verification | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|---|---|
| `REG-DEF001-UNIT` | Unit (`JUnit + Mockito`) | Executed `AuthServiceTest` (`13` tests) simulating `MailAuthenticationException`, `MailSendException`, and `MessagingException` during patient registration and forgot-password | User & token persisted (`isActive=false`); no exception thrown to client | All `13/13` tests in `AuthServiceTest` + `2/2` in `DevAuthToolsControllerTest` passed | **PASS** | [Unit_Test_Report.md](Unit_Test_Report.md) |
| `REG-DEF001-API-REG` | API (`REST`) | `POST /api/auth/register/patient` with valid 8-char password while SMTP is unconfigured | `201 Created`, `isActive=false`, token retrievable via `dev` endpoint | Returned **`201 Created`** (`id=13`); `GET /api/auth/dev/verification-token` returned **`200 OK`** | **PASS** | `run_api_tests_phase5.py` |
| `REG-DEF001-API-PWD` | API (`REST`) | `POST /api/auth/forgot-password` for registered email while SMTP is unconfigured | `200 OK` (`"password reset email sent"`) | Returned **`200 OK`** `{"message":"password reset email sent"}` | **PASS** | `run_api_tests_phase5.py` |
| `REG-DEF001-UI` | UI (`Selenium`) | Registered fresh user via `/patient-register` in headless Chrome (`8`-char boundary password) | Redirects to `/signup?registered=true` with `"Registration Successful"` and `0` console errors | Redirected cleanly with success toast and **`0` console errors** | **PASS** | `verify_additional_ui_and_regression.py` |
| `REG-UI-RECOVERY` | UI (`Selenium`) | Executed Forgot Password form submission (`UI-FORGOT-PWD`), Reset Password `<8`-char validation (`UI-RESET-PWD-BVA7`), and `/register` route check (`UI-REGISTER-ROUTE`) | All 3 UI flows behave as designed with `0` console errors | All **4/4** checks in Run 2 passed with `0` console errors | **PASS** | [13_forgot_password_success.png](../Test-Evidence/screenshots/13_forgot_password_success.png), [14_reset_password_min8_validation.png](../Test-Evidence/screenshots/14_reset_password_min8_validation.png), [15_register_route_check.png](../Test-Evidence/screenshots/15_register_route_check.png) |

---

## 2. Negative Regression Confirmation on Open Defects (Phase 5 Cycles)

Because application code was frozen before Phase 4/5 testing, known open defects were re-verified to confirm current reproducible behavior without falsely marking them fixed:

| Defect ID | Retest Scope | Latest Verified Result | Status |
|---|---|---|---|
| **DEF-002** | Anonymous `GET /api/patients`, `/bookings`, `/payments`, `/samples` + `PATIENT` `PUT /api/payments/1` + `PATIENT` UI `/patients` | Still reproducible (`200 OK` without required role checks) | **Still Open** |
| **DEF-003** | `DOCTOR` `DELETE /patients`, `/tests`, `/payments` + `LAB_TECH`/`DOCTOR` `/dashboard/stats` & login redirect | Still reproducible (**`HTTP 500 Access Denied`** instead of `403`, UI redirects to `/dashboard`) | **Still Open** |
| **DEF-007** | `POST /api/bookings` (`patientId=999999`, `bookingDate=null`) | Still reproducible (**`HTTP 500`** unhandled exception) | **Still Open** |

---

## 3. Conclusion
- **Fixed Item Stability**: `DEF-001` remains fully resolved across unit, API, and browser UI layers (`AuthService.sendEmailSafely()` + `DevAuthToolsController`), introducing no side effects on email verification or duplicate-email checks (`TC-AUTH-01`, `TC-AUTH-02`, `TC-AUTH-06`, `TC-AUTH-07` all **PASS**).
- **New Critical Regression Risk Identified**: `DEF-011` (duplicate payment creation in `TC-PAY-02`) introduces a live database integrity state where existing `@OneToOne` queries fail globally across `/bookings`, `/payments`, `/samples`, `/patients/bookings`, and `/dashboard/recent-activity`. Fixing `DEF-011` and re-running end-to-end API + UI regression is a mandatory prerequisite before release.
