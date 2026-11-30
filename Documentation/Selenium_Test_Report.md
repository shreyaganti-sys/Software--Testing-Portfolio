# Selenium / Browser UI Testing Report – PathLab

| Field | Details |
|---|---|
| **Tooling** | Python `3.15.2` + Selenium WebDriver `4.54.0` + Google Chrome (`headless=new`, `1440x900`) |
| **Frontend URL** | `http://localhost:5173` |
| **Scripts** | [verify_frontend_browser.py](../Test-Evidence/verify_frontend_browser.py), [verify_additional_ui_and_regression.py](../Test-Evidence/verify_additional_ui_and_regression.py), [verify_staff_rbac_ui.py](../Test-Evidence/verify_staff_rbac_ui.py) |
| **Screenshots** | [Test-Evidence/screenshots](../Test-Evidence/screenshots) (`26` PNG files numbered across `01`–`21`) |

---

## 1. Execution Summary Across Selenium Runs

| Run | Scope | Executed | Passed | Failed (Defects) | Blocked |
|---|---|---:|---:|---:|---:|
| **Run 1 (`verify_frontend_browser.py`)** | Public pages, Patient Reg/Verify/Login/Portal/Logout, Patient RBAC (`FE-001`–`FE-013`) | 13 | 8 | 5 | 0 |
| **Run 2 (`verify_additional_ui_and_regression.py`)** | `DEF-001` regression (8-char BVA), Forgot Password, Reset Password `<8` check, `/register` route | 4 | 4 | 0 | 0 |
| **Run 3 (`verify_staff_rbac_ui.py` — `task-418` & `task-429`)** | `ADMIN`, `LAB_TECH`, `DOCTOR` login & UI navigation + Patient 9 cascade & Patient 8 `New Booking` modal | 6 (`task-418`) | 2 (`ADMIN /tests`, `LAB_TECH /tests`) | 4 (`ADMIN /dashboard`, `ADMIN /bookings`, `LAB_TECH /dashboard`, `DOCTOR /dashboard`) | 2 (`Patient 9 cascade` timed out waiting for `Welcome back!` due to `DEF-011`; `Patient 8 New Booking` blocked in `task-429` by backend `:8080` timeout) |

*(Note: Run 1 corresponds to master cases `FE-001`–`FE-013`; Run 2 & Run 3 verify regression and `TC-AUTH-08` / `TC-TEST-03` / `TC-PAT-05` / `TC-DASH-01` / `TC-RBAC-02` in Chrome without double-counting master totals.)*

---

## 2. Key UI & Console Findings

1. **Public & Patient Portal Flows (`01`–`03`, `05b`, `08b`, `09b`, `10b`, `12`–`15`)**:
   - Home, Test Catalog, Signup, Valid Patient Registration (including 8-char BVA password), Forgot Password, Reset Password client-side `<8` validation, Patient Dashboard, Profile Update, Bookings/Payments tabs, and Logout all rendered cleanly with `0` console errors.
2. **UI Validation & UX Defects Confirmed in Browser**:
   - **`DEF-004` (`04_register_6char_validation_mismatch.png`)**: `PatientRegisterPage.tsx` accepts 6-char password `"Pass12"`, then fails backend validation with `HTTP 400`.
   - **`DEF-005` (`06_login_unverified_rejected.png`)**: Unverified login shows generic `"Invalid input or user type."` instead of `"Email not verified"`.
   - **`DEF-006` (`07_verify_email_success.png`)**: React 18 `StrictMode` triggers `GET /api/auth/verify-email` twice, producing a `400` console error on the second call.
3. **Role-Based UI & Cascading Defects (`11a`, `11b`, `16`–`21`)**:
   - **`DEF-002` (`11b_patient_accessing_staff_patients.png`)**: Logged-in `PATIENT` accessing `/patients` sees all patients' PII (`name`, `email`, `contactNumber`, `age`, `gender`).
   - **`DEF-003` (`11a`, `19`, `21`)**: `LAB_TECH` and `DOCTOR` redirect to `/dashboard` upon login (same as `ADMIN`), where `/api/dashboard/*` returns `HTTP 500 Access Denied` instead of `403`, displaying `"Failed to load dashboard data. Please try again later."`
   - **`DEF-011` Cascade (`16_admin_dashboard.png`, `18_admin_bookings.png`)**: After `TC-PAY-02` created duplicate payment `id=2` for `bookingId=1`, `ADMIN` visiting `/dashboard` (`/recent-activity` `500`) and `/bookings` (`GET /api/bookings` `500`) saw empty/error states, and `Patient 9` visiting `/patient-client` timed out waiting for `"Welcome back!"`.
   - **`ADMIN` & `LAB_TECH` `/tests` (`17_admin_tests_catalog.png`, `20_labtech_tests.png`)**: Rendered `Lipid Profile` (`₹600`) and `Complete Blood Count (CBC)` (`₹500`) cleanly (`0` console errors).
