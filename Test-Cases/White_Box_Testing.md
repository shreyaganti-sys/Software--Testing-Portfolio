# White-Box Testing Design & Code Inspection – PathLab

This document analyzes PathLab's backend Java source code (`app/pathlab-backend/src/main/java/com/pathlab/`) for control-flow paths, decision branches, exception handling behavior, statement/branch coverage opportunities, and JUnit 5 unit test design.

> **Coverage Honesty Statement**: Line and branch coverage percentages (e.g., via JaCoCo) have **not yet been measured** in this workspace. Only the structural branch analysis and currently executed JUnit test count (`12/12 passed` in `AuthServiceTest` and `DevAuthToolsControllerTest`) are reported as verified facts.

---

## 1. Inspected Methods, Decision Branches & Conditions

### 1.1 `AuthService.java`
1. **`registerPatient(RegisterPatientRequest, String)`** (lines 46–78):
   - **Branch 1**: `if (patientRepository.existsByEmail(...) || userRepository.existsByEmail(...))` -> throws `IllegalArgumentException("Email already in use")` (short-circuit OR across two tables).
   - **Branch 2 (`sendEmailSafely`, lines 221–234)**:
     - Path A: `emailService.sendVerificationEmail(...)` succeeds -> logs `INFO`.
     - Path B: `MailAuthenticationException` caught -> logs `WARN` + optional dev link (`if (logVerificationLinks)`).
     - Path C: `MailException | MessagingException | IOException` caught -> logs `WARN` + optional dev link.
2. **`registerUser(RegisterUserRequest, String)`** (lines 80–131):
   - **Branch 1**: Duplicate email in `patients` OR `users`.
   - **Branch 2**: `if (userRepository.existsByRole(Role.ADMIN))`:
     - `request.getAdminEmail() == null || request.getAdminPassword() == null` -> `IllegalArgumentException`.
     - `admin` not found -> `IllegalArgumentException`.
     - `admin.getRole() != Role.ADMIN` -> `IllegalArgumentException`.
     - `!admin.getIsActive()` -> `IllegalStateException`.
     - `!passwordEncoder.matches(...)` -> `IllegalArgumentException`.
3. **`login(LoginRequest)`** (lines 134–161):
   - **Branch 1**: `if (userType != null && userType.equalsIgnoreCase("PATIENT"))` vs. staff default path.
   - **Sub-branches (each path)**: email missing -> `IllegalArgumentException`; `!isActive` -> `IllegalStateException`; `!passwordEncoder.matches(...)` -> `IllegalArgumentException`; valid -> JWT generated.
4. **`verifyEmail(String)`** (lines 164–180):
   - Token missing -> `IllegalArgumentException("Invalid token")`; `evt.getExpiryDate().isBefore(now)` -> `IllegalArgumentException("Token expired")`; `UserType.PATIENT` vs. `UserType.USER`.
5. **`forgotPassword` & `resetPassword`** (lines 193–250):
   - `userType == PATIENT` vs. `USER`; email missing; `sendEmailSafely` branches; reset token invalid/expired.

### 1.2 `JwtUtil.java` & `JwtAuthenticationFilter.java`
- **`JwtUtil.generateAccessToken(String subject, Map<String, Object> claims)`** (`JwtUtil.java` lines 30–40):
  - **Defect Detected via White-Box Inspection**: Calls `.setSubject(subject)` *before* `.setClaims(claims)`. In JJWT `0.11.5`, `setClaims(Map)` replaces the `Claims` instance, wiping out `sub` unless `"sub"` is inside `claims`. Consequently, `claims.getSubject()` in `JwtAuthenticationFilter.doFilterInternal()` evaluates to `null`.
- **`JwtAuthenticationFilter.doFilterInternal()`** (`JwtAuthenticationFilter.java` lines 36–62):
  - Branch 1: `authHeader != null && authHeader.startsWith("Bearer ")`
  - Branch 2: `!blacklistedJwtRepository.existsByToken(token)`
  - Branch 3: `rolesObj instanceof List<?>` vs. `else if (rolesObj instanceof String roleStr)` vs. empty authorities.
  - Branch 4: `catch (Exception ignored)` silently leaves `SecurityContext` unauthenticated on malformed/expired tokens.

### 1.3 `BookingService.java`
- **`createBooking(CreateBookingRequest)`** (lines 61–109):
  - Branch 1: Patient missing -> `RuntimeException`.
  - Branch 2: `if (request.getTestIds() != null && !request.getTestIds().isEmpty())` -> creates `BookingTest`, `Sample` (`COLLECTION_PENDING`), sums `test.getPrice() != null ? test.getPrice() : BigDecimal.ZERO`, creates `Payment` (`PENDING`).
  - **Gap**: If `testIds` is empty/null, no `Payment` or `Sample` is created, and `request.getTestIds()` containing non-existent test IDs is silently ignored by `findAllById`.
- **`updateBooking(Long, UpdateBookingRequest)`** (lines 113–161):
  - Branches on `bookingDate != null`, `status != null`, `testIds != null`, and `existingBT != null` vs. new `BookingTest`.
  - **White-Box Defect**: Missing branch to create `Sample` rows for newly added tests or update `Payment.amount`.

### 1.4 `SampleService.java` & `TestResultService.java`
- **`SampleService.updateSample()`** (`SampleService.java` lines 77–99):
  - Branches on `collectedBy != null`, `status != null`, `status == SampleStatus.COLLECTED` (updates `collectedAt`), and `notes != null`.
  - **Gap**: No state-machine validation on `status` transitions.
- **`TestResultService.saveResultsForTest()`** (`TestResultService.java` lines 31–90):
  - Branch: `testResultRepository.findByBookingAndParameter(...)` -> updates existing `TestResult` vs. inserts new `TestResult`.
  - **White-Box Bug**: On update branch (lines 56–63), `bookingTest.setInterpretation(...)` is **skipped** (it is only executed on line 75 in the insert path)!
- **`TestResultService.determineStatus()`** (lines 153–156):
  - Single hardcoded statement `return "Normal";` (zero branches; range evaluation unimplemented).

### 1.5 `PaymentService.java`, `DashboardService.java` & `GlobalExceptionHandler.java`
- **`PaymentService.createPayment()`** (lines 33–44): Always sets `.paidAt(LocalDateTime.now())` regardless of `paymentStatus == PENDING`.
- **`DashboardService.getDashboardStats()`** (lines 45–86):
  - `if (totalRevenue == null)` guard; `if (previousMonthBookings > 0)` growth calculation (avoids divide-by-zero when `previousMonthBookings == 0`).
- **`GlobalExceptionHandler.java`** (lines 15–42):
  - Handlers exist ONLY for `MethodArgumentNotValidException` (`400`), `IllegalArgumentException` (`400`), `IllegalStateException` (`403`), and generic `Exception` (`500`).
  - **White-Box Defect (`DEF-003`)**: Because Spring Security's `AccessDeniedException` / `AuthorizationDeniedException` is a `RuntimeException` thrown inside controller method invocation (`@PreAuthorize`), it matches `@ExceptionHandler(Exception.class)` and returns **`HTTP 500`** instead of **`HTTP 403`**.

---

## 2. Statement & Branch Coverage Opportunities

| Class | High-Priority Uncovered / Partially Covered Targets | Key Branches to Cover |
|---|---|---|
| `AuthService` | `AuthServiceTest` already covers 10 cases; remaining branches: duplicate email, invalid admin role/unverified/wrong password, `USER` login, invalid/expired reset token, `logout` | `existsByEmail`, `existsByRole` admin checks, `resetPassword` token expiry |
| `DevAuthToolsController` | `DevAuthToolsControllerTest` covers 2 cases (`PATIENT` found, missing); remaining: `USER` lookup, found account with no pending token (`404`) | `resolvedType == USER`, `token == null` |
| `BookingService` | **0 unit tests currently** | Empty `testIds`, non-empty `testIds` sum + `Sample`/`Payment` creation, `updateBooking` merge |
| `SampleService` | **0 unit tests currently** | `COLLECTED` timestamp branch, `collectedBy` null vs. valid vs. missing user |
| `TestService` | **0 unit tests currently** | `createTestWithParameters`, `updateTest` with empty vs. non-empty `parameters`, `deleteTest` |
| `TestResultService` | **0 unit tests currently** | Insert vs. update `TestResult` (verifying interpretation bug), `deleteResultsForTest` reset to `PENDING` |
| `PaymentService` | **0 unit tests currently** | `createPayment`, `updatePayment`, `deletePayment` (detach booking), `getInvoiceData` |
| `DateUtils` & `JwtUtil` | **0 unit tests currently** | `calculateAge(null)` vs. valid DOB; `JwtUtil.parseClaims` subject verification |

---

## 3. Planned JUnit 5 + Mockito Unit Test Design

| Planned Test Suite | Target Class | Planned Test Cases |
|---|---|---|
| `AuthServiceTest` *(Existing — 10 tests)* | `AuthService` | Expand with duplicate email, invalid/unverified admin on `registerUser`, and `logout` token blacklisting |
| `BookingServiceTest` *(Planned)* | `BookingService` | `createBooking` creates `BookingTest`/`Sample`/`Payment` and sums prices; `createBooking` missing patient throws; `updateBooking` merges tests |
| `SampleServiceTest` *(Planned)* | `SampleService` | `updateSample` to `COLLECTED` sets `collectedAt`; missing user/sample throws |
| `TestResultServiceTest` *(Planned)* | `TestResultService` | `saveResultsForTest` marks booking `COMPLETED`; `deleteResultsForTest` resets to `PENDING`; `getResultsGroupedByTest` groups parameters |
| `PaymentServiceTest` *(Planned)* | `PaymentService` | `createPayment`, `updatePayment`, `deletePayment` detaches booking, `getInvoiceData` builds model |
| `DateUtilsTest` & `JwtUtilTest` *(Planned)* | `DateUtils`, `JwtUtil` | `calculateAge` null & boundary birthdays; `JwtUtil` token generation & claims parsing (`sub` bug check) |
