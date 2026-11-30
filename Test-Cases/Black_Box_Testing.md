# Black-Box Testing Design – PathLab

This document applies standard black-box test design techniques (**Equivalence Partitioning**, **Boundary Value Analysis**, **Decision Table Testing**, and **State Transition Testing**) strictly to PathLab's verified DTO constraints, UI validations, business rules, and workflows.

---

## 1. Equivalence Partitioning (EP)

| Input Field / Module | Valid Equivalence Partition(s) | Invalid Equivalence Partition(s) |
|---|---|---|
| **Patient Email** (`RegisterPatientRequest`) | Standard email (`user@example.com`), not already in `patients` or `users` | Blank/whitespace, missing `@`/domain (`abc.com`), duplicate email in `patients` or `users` |
| **Patient Gender** (`RegisterPatientRequest`) | `"M"`, `"F"`, `"O"` | Lowercase (`"m"`), full word (`"Male"`), other letters (`"X"`), blank |
| **Patient Password** (`RegisterPatientRequest`) | Length `8..255` characters | Empty/blank, length `1..5` (rejected by UI & backend), length `6..7` (accepted by UI `>=6`, rejected by backend `@Size(min=8)` — `DEF-004`), length `>255` |
| **Staff Role** (`RegisterUserRequest`) | `"ADMIN"`, `"LAB_TECH"`, `"DOCTOR"` (case-insensitive via `.toUpperCase()`) | `"PATIENT"`, `"MANAGER"`, blank, arbitrary string (`IllegalArgumentException` -> `400`) |
| **Login `userType`** (`LoginRequest`) | `"PATIENT"` (checks `patients`), `"USER"` or omitted/null (checks `users`) | Non-existent email for chosen table (e.g., patient email with `userType: "USER"` -> `400 Invalid credentials`) |
| **Test `sampleType`** (`CreateTestRequest`) | `"BLOOD"`, `"URINE"`, `"SALIVA"`, `"TISSUE"`, `"OTHER"` | `"HAIR"`, lowercase `"blood"` (Jackson enum deserialization error) |
| **Test `price`** (`CreateTestRequest`) | Positive decimal (`> 0.0`, e.g., `250.00`, `1499.99`) | `0.00`, negative (`-10.00`), `null`, non-numeric string |
| **Sample `status`** (`UpdateSampleRequest`) | `COLLECTION_PENDING`, `COLLECTED`, `IN_TRANSIT`, `RECEIVED`, `TESTED`, `DISCARDED` | Unknown enum string (`"LOST"`) |
| **Payment `paymentStatus`** (`CreatePaymentRequest`) | `"PENDING"`, `"PAID"` | `"REFUNDED"`, `"CANCELLED"`, lowercase invalid enum |

### Representative EP Test Cases (Planned — Not Yet Executed Unless Linked)
| EP ID | Linked TC ID | Partition Tested | Test Input | Expected Outcome |
|---|---|---|---|---|
| `EP-01` | `TC-REG-01` | Valid Patient EP | `gender="M"`, `email="new@example.com"`, `password="Password@123"` | `HTTP 201` (`"verification email sent"`) |
| `EP-02` | `TC-REG-03` | Invalid Gender EP | `gender="X"` | `HTTP 400` validation error (`gender must be one of M,F,O`) |
| `EP-03` | `TC-REG-04` | Duplicate Email Cross-Table EP | Email already present in `patients` or `users` | `HTTP 400` (`"Email already in use"`) |
| `EP-04` | `TC-TEST-02` | Invalid Sample Type EP | `sampleType="HAIR"` | `HTTP 400` / JSON parse rejection |
| `EP-05` | `TC-AUTH-08` | Invalid Staff Role EP | `role="RECEPTIONIST"` | `HTTP 400` (`No enum constant com.pathlab.entity.enums.Role.RECEPTIONIST`) |

---

## 2. Boundary Value Analysis (BVA)

| Field / Parameter | Backend Constraint | Frontend Constraint | Boundary Test Values |
|---|---|---|---|
| **Password Length** | `@Size(min = 8, max = 255)` | `PatientRegisterPage`: `>= 6`; `ResetPasswordPage`: `>= 8` | `5` (invalid both), `6` (`DEF-004` UI pass / API 400), `7` (`DEF-004` UI pass / API 400), `8` (min valid), `255` (max valid), `256` (invalid) |
| **Patient / User Name** | `@NotBlank`, `@Size(max = 100)` | Non-empty check | `0` chars (invalid), `1` char (min valid), `100` chars (max valid), `101` chars (invalid `400`) |
| **Contact Number** | `@Size(max = 15)` | Exactly 10 digits (`PatientRegisterPage.tsx` line 64) | `9` digits (UI invalid), `10` digits (UI & API valid), `15` digits (API max valid, UI rejects), `16` digits (API invalid `400`) |
| **Test Price** | `@DecimalMin(value = "0.0", inclusive = false)` | `price > 0` in `TestPage.tsx` | `-0.01` (invalid), `0.00` (invalid `400`), `0.01` (min valid `201`) |
| **Test Parameters List** | `@NotNull`, `@Size(min = 1)` (`CreateTestRequest`) | `parameters.length >= 1` | `0` items (invalid `400`), `1` item (min valid `201`) |
| **Dashboard `months` / `limit`** | `@RequestParam(defaultValue = "6")` / `"10"` | Fixed `6` / `10` | `months=1`, `months=6`, `months=0` (empty list), `limit=0` (empty list), `limit=1` |

### BVA Test Cases
| BVA ID | Linked TC ID | Boundary Condition | Input Value | Expected Result |
|---|---|---|---|---|
| `BVA-01` | `FE-004` *(Executed)* | Password length = 6 (UI vs API mismatch) | `"Pass12"` | UI should reject `<8`; currently UI submits and backend returns `HTTP 400` (**FAIL — `DEF-004`**) |
| `BVA-02` | `TC-REG-05` | Password length = 7 (just below backend min) | `"Pass123"` | Backend returns `HTTP 400` validation error |
| `BVA-03` | `TC-REG-06` | Password length = 8 (exact backend min) | `"Pass1234"` | `HTTP 201 Created` |
| `BVA-04` | `TC-REG-07` | Password length = 256 (above max 255) | 256-char string | `HTTP 400` validation error |
| `BVA-05` | `TC-REG-08` | Name length = 100 vs. 101 | 100 `'A'`s / 101 `'A'`s | `100` -> `201`; `101` -> `400` |
| `BVA-06` | `TC-TEST-03` | Test price = `0.00` vs. `0.01` | `0.00` / `0.01` | `0.00` -> `400`; `0.01` -> `201` |
| `BVA-07` | `TC-TEST-04` | Parameters count = `0` vs. `1` | `[]` / `[1 param]` | `0` -> `400`; `1` -> `201` |

---

## 3. Decision Table Testing

### 3.1 Staff User Registration (`AuthService.registerUser`)
Conditions:
- **C1**: Any `ADMIN` already exists in `users` (`existsByRole(ADMIN)`)
- **C2**: `adminEmail` & `adminPassword` provided
- **C3**: Referenced admin has `role == ADMIN` and `isActive == true`
- **C4**: `adminPassword` matches BCrypt hash

| Rule | C1 (Admin Exists) | C2 (Creds Supplied) | C3 (Active Admin) | C4 (Password Match) | Expected Action / HTTP Response |
|---|---|---|---|---|---|
| **R1** | No | N/A | N/A | N/A | Create staff user (`isActive=false`), save token -> `201 Created` |
| **R2** | Yes | No | N/A | N/A | Throw `IllegalArgumentException("Admin credentials required...")` -> `400` |
| **R3** | Yes | Yes | No (not ADMIN) | N/A | Throw `IllegalArgumentException("Only ADMIN can authorize...")` -> `400` |
| **R4** | Yes | Yes | No (`isActive=false`) | N/A | Throw `IllegalStateException("Admin account is not verified")` -> `403` |
| **R5** | Yes | Yes | Yes | No | Throw `IllegalArgumentException("Invalid admin credentials")` -> `400` |
| **R6** | Yes | Yes | Yes | Yes | Create staff user (`isActive=false`), save token -> `201 Created` |

### 3.2 Login Authentication (`AuthService.login`)
| Rule | `userType` | Account Exists in Target Table | `isActive == true` | Password Matches | Expected Outcome |
|---|---|---|---|---|---|
| **L1** | `PATIENT` / `USER` | No | N/A | N/A | `400 Bad Request` (`"Invalid credentials"`) |
| **L2** | `PATIENT` / `USER` | Yes | No | N/A | `403 Forbidden` (`"Email not verified"`) |
| **L3** | `PATIENT` / `USER` | Yes | Yes | No | `400 Bad Request` (`"Invalid credentials"`) |
| **L4** | `PATIENT` | Yes | Yes | Yes | `200 OK` + JWT (`ROLE_PATIENT`, `userType=PATIENT`) |
| **L5** | `USER` / null | Yes | Yes | Yes | `200 OK` + JWT (`ROLE_<ROLE>`, `userType=USER`) |

### 3.3 Expected vs. Actual RBAC Decision Table (from Code Inspection)
| Endpoint Group | Anonymous | `ROLE_PATIENT` | `ROLE_DOCTOR` | `ROLE_LAB_TECH` | `ROLE_ADMIN` |
|---|---|---|---|---|---|
| `GET /api/patients` | `200` *(Bug `DEF-002`)* | `200` *(Bug `DEF-002`)* | `200` | `200` | `200` |
| `POST/PUT /api/patients` | `500`* | `500`* | `201/200` | `201/200` | `201/200` |
| `DELETE /api/patients/{id}` | `500`* | `500`* | `500`* | `204` | `204` |
| `GET/POST /api/bookings` | `200/201` *(Gap)* | `200/201` | `200/201` | `200/201` | `200/201` |
| `/api/bookings/*/results/**` | `200` *(Gap)* | `200` *(Gap)* | `200` | `200` | `200` |
| `GET /api/dashboard/stats` | `403` (Filter) | `500` *(`DEF-003`)* | `500` *(`DEF-003`)* | `500` *(`DEF-003`)* | `200` |

*\*Note: `@PreAuthorize` denials inside controllers are caught by `GlobalExceptionHandler.@ExceptionHandler(Exception.class)` and returned as `HTTP 500` instead of `403` (`DEF-003`).*

---

## 4. State Transition Testing

### 4.1 Account & Email Verification State Machine
```text
[Not Registered] --(registerPatient/User)--> [Inactive (isActive=false, token saved)]
[Inactive]       --(login attempt)---------> [Inactive] (403 "Email not verified")
[Inactive]       --(verifyEmail valid)-----> [Active (isActive=true, token deleted)]
[Active]         --(login valid)-----------> [Authenticated (JWT issued)]
[Authenticated]  --(logout)----------------> [Token Blacklisted -> 401 on reuse]
```

### 4.2 Booking Lifecycle State Machine (`BookingStatus`)
```text
[New] --(createBooking)--> [PENDING]
[PENDING] --(saveResultsForTest)--> [COMPLETED]
[COMPLETED] --(deleteResultsForTest)--> [PENDING]
[PENDING] --(updateBooking status=CANCELLED)--> [CANCELLED]  (API only; hidden in BookingsPage UI)
```

### 4.3 Sample Lifecycle State Machine (`SampleStatus`)
```text
[COLLECTION_PENDING] ---> [COLLECTED] ---> [IN_TRANSIT] ---> [RECEIVED] ---> [TESTED]
         \
          `--------------------------------------------------------------> [DISCARDED]
```
- **Valid Transition Side-Effect**: Transitioning to `COLLECTED` updates `Sample.collectedAt = LocalDateTime.now()`.
- **Negative State Transition Test (`ST-SAMP-04`)**: Transitioning backward from `DISCARDED` -> `TESTED` or `TESTED` -> `COLLECTION_PENDING` via `PUT /api/samples/{id}` is currently **accepted** by `SampleService` because no transition guard exists.

### 4.4 Payment Lifecycle State Machine (`PaymentStatus`)
```text
[Booking Created] --> [PENDING] --(updatePayment status=PAID)--> [PAID]
```
- Note: `PaymentService.createPayment()` sets `paidAt = LocalDateTime.now()` even when initial status is `PENDING`.
