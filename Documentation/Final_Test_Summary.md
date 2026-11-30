# Final Test Summary Report – PathLab (Phase 5)

| Field | Details |
|---|---|
| **Project** | PathLab – Diagnostic Pathology Lab Management System |
| **Phase Covered** | Phase 5: Test Execution, Defect Logging & Evidence Reporting |
| **Test Window** | 2026-11-28 to 2026-11-30 |
| **Master Source of Truth** | [Test_Cases.md](../Test-Cases/Test_Cases.md) |

---

## 1. Aggregate Execution Metrics

### 1.1 Master Test Case Portfolio (`45` Cases in `Test_Cases.md`)
| Group | Total | Executed | Passed | Failed | Blocked | Not Executed |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Browser Verification (`FE-001`–`FE-013`) | 13 | 13 | 8 | 5 | 0 | 0 |
| API & E2E Functional Suite (`TC-AUTH`..`TC-UNIMP`) | 32 | 31 | 21 | 10 | 1 | 0 |
| **Master Portfolio Total** | **45** | **44** | **29** | **15** | **1** | **0** |

- **Master Execution Rate**: `44 / 45 = 97.78%`
- **Master Pass Rate (of Executed)**: `29 / 44 = 65.91%`
- **Master Failure Rate (of Executed)**: `15 / 44 = 34.09%`
- **Blocked Case**: `TC-PAT-05` (`Patient Portal New Booking modal in Chrome UI`), blocked when Patient 9 hit `DEF-011` (`task-418`) and backend `PID 25748` stopped responding on `:8080` during Patient 8 retry (`task-429`).

### 1.2 Supporting Automated Suite Runs (Counted Separately to Prevent Double-Counting)
| Suite | Script / Command | Status | Executed | Expected Behavior | Defect / Blocked |
|---|---|---|---:|---:|---:|
| **JUnit 5 + Mockito (`task-354`)** | `mvn test "-Dtest=!PathLabApplicationTests"` | **Completed (`BUILD SUCCESS`)** | 34 | 34 Passed | 0 Failed / 0 Skipped |
| **API Phase 5 Non-Staff** | `run_api_tests_phase5.py` | **Completed** | 25 | 18 checks expected | 7 checks exposed `DEF-002`/`DEF-007` |
| **API Staff, RBAC & E2E (`task-410`)** | `run_staff_and_rbac_api_tests.py` | **Completed** | 56 | 35 checks expected | 21 checks exposed defects |
| **Selenium Run 1 (`task-261`)** | `verify_frontend_browser.py` (`FE-001`–`FE-013`) | **Completed** | 13 | 8 Passed | 5 Failed (`DEF-002`–`006`) |
| **Selenium Run 2 (`task-367`)** | `verify_additional_ui_and_regression.py` | **Completed** | 4 | 4 Passed | 0 Failed |
| **Selenium Run 3 (`task-418`)** | `verify_staff_rbac_ui.py` (Run 1) | **Partial / Timed Out at Patient 9** | 6 staff UI checks | 2 Passed (`/tests` as `ADMIN`, `LAB_TECH`) | 4 Failed (`/dashboard` & `/bookings`), plus 1 Timeout (`Pt 9` `DEF-011`) |
| **Selenium Run 4 (`task-429`)** | `verify_staff_rbac_ui.py` (Run 2) | **Failed / Blocked (`:8080` timeout)** | 0 completed | 0 | Blocked (`PID 25748` timeout on `ADMIN` login before `Pt 8`) |

*(Note: Individual sub-requests in `run_api_tests_phase5.py` and `staff_rbac_api_results.json` test multiple assertions per master `TC-*` test case; the `32` `TC-*` rows in Section 1.1 reflect the strict roll-up onto the planned test cases.)*

---

## 2. Key Risk & Defect Findings
1. **Critical Security Risk (`DEF-002`)**: Anonymous `GET` requests to `/api/patients`, `/api/bookings`, `/api/payments`, and `/api/samples` succeed (`200 OK` prior to `DEF-011`), authenticated `PATIENT` accounts can execute `PUT /api/payments/1` (`200 OK`), and `/patients` renders patient PII to `PATIENT` sessions in the frontend UI.
2. **Critical Data Integrity & Availability Cascade (`DEF-011`)**: `payments.booking_id` lacks a database `UNIQUE` constraint and `PaymentService.createPayment()` permits creating a second payment for an already-paid booking (`201 Created`). This permanently breaks Hibernate `@OneToOne` fetching across `/bookings`, `/payments`, `/samples`, `/bookings/{id}/results`, `/dashboard/recent-activity`, and Patient 9's `/patients/bookings` (`HTTP 500 More than one row with the given identifier was found`).
3. **Broken Authorization Error Mapping & Staff Routing (`DEF-003`)**: `GlobalExceptionHandler` converts Spring Security `AccessDeniedException` into `HTTP 500` instead of `403`, and `LAB_TECH` / `DOCTOR` users are routed to `/dashboard` upon login.
4. **Domain Logic & Validation Gaps (`DEF-007`, `DEF-008`, `DEF-009`, `DEF-010`)**:
   - Missing booking validation (`HTTP 500` on invalid `patientId` / null `bookingDate`).
   - `PUT /api/bookings/{id}` does not add samples or recalculate `Payment.amount`.
   - `SampleService` permits `DISCARDED -> TESTED`.
   - `TestResultService.determineStatus()` always outputs `"Normal"`.

---

## 3. Exit Criteria Evaluation

| Exit Criterion (from `Test_Plan.md`) | Target | Actual Status | Verdict |
|---|---|---|---|
| Master test case execution | >= 95% | **97.78%** (`44 / 45` executed; `1` blocked) | **Met (with 1 Blocked noted)** |
| Critical / P0 defects open | `0` Critical open | **2 Critical Open** (`DEF-002`, `DEF-011`) + **3 High Open** (`DEF-003`, `DEF-007`, `DEF-008`) | **Not Met (Release Hold)** |
| Unit tests passing | 100% of executed | **34 / 34 passed** (`PathLabApplicationTests` excluded) | **Met (Isolated Suite)** |
| Evidence & reports archived | Complete | **26** PNG screenshots (`01`–`21`), Postman JSON, API JSON logs, and Phase 5 Markdown reports saved | **Met** |

**Release Recommendation**: **DO NOT RELEASE TO PRODUCTION** until **DEF-002** (RBAC), **DEF-011** (Unique `booking_id` on `payments` + cleanup), **DEF-003** (`403` handler + role landing route), **DEF-007**, and **DEF-008** are fixed and re-tested.

---

## 4. Cleanup & Operational Next Steps
1. **Unfreeze / Restart Backend (`localhost:8080`)**: If you wish to unblock and visually verify `TC-PAT-05` (`Patient 8 New Booking modal`), restart the backend process on port `8080` in your terminal and re-run `verify_staff_rbac_ui.py` (skipping Patient 9 or inspecting after `DEF-011` fix).
2. **Database Cleanup (When Testing Is Complete)**:
   - Execute [dev_staff_cleanup.sql](../Test-Evidence/dev_staff_cleanup.sql) to deactivate the 3 temporary staff accounts (`is_active = FALSE`) without deleting evidence.
   - *(Optional before demo)*: Remove the test-created duplicate payment row (`payment_id = 2` for `booking_id = 1`) in `pathlab_db` if restoring Patient 9's portal for live demonstration.
3. **Portfolio Documentation**: Review Phase 5 outputs before authorizing Git commit/push or Phase 6 Final Portfolio consolidation.
