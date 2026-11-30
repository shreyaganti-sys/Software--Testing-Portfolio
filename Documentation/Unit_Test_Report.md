# Unit Testing Report – PathLab

| Field | Details |
|---|---|
| **Framework** | JUnit 5 (Jupiter) + Mockito + Maven Surefire `3.5.3` |
| **JDK / Build Tool** | Oracle JDK `21.0.1`, Apache Maven `3.10.2` |
| **Command Executed** | `mvn test "-Dtest=!PathLabApplicationTests"` |
| **Execution Result** | **34 Tests Run, 0 Failures, 0 Errors, 0 Skipped (`BUILD SUCCESS` in 15.033 s)** |

*(Note: `PathLabApplicationTests` was excluded because it loads `@SpringBootTest` requiring live DB/mail environment variables; service and controller unit tests run isolated via Mockito without touching `pathlab_db`.)*

---

## 1. Test Suite Breakdown

| Test Class | Target Class | Tests Run | Passed | Failed | Key Behaviors & White-Box Paths Verified |
|---|---|---:|---:|---:|---|
| `DevAuthToolsControllerTest` | `DevAuthToolsController` | 2 | 2 | 0 | Pending token lookup for unverified patient (`200`); missing patient (`404`) |
| `AuthServiceTest` | `AuthService` | 13 | 13 | 0 | Email delivery success; `MailAuthenticationException`, `MailSendException`, `MessagingException` caught without failing registration (`isActive` remains `false`, token saved); staff registration with/without admin creds; duplicate email rejection; `verifyEmail` valid & expired; `login` unverified vs verified; `forgotPassword` SMTP failure tolerance; `resetPassword` expired token |
| `BookingServiceTest` | `BookingService` | 3 | 3 | 0 | `createBooking` auto-generates `BookingTest`, `Sample` (`COLLECTION_PENDING`), and `Payment` (`PENDING`, summed price); missing patient throws; `updateBooking` preserves existing `interpretation` |
| `DashboardServiceTest` | `DashboardService` | 2 | 2 | 0 | `getDashboardStats` zero previous-month growth & null revenue guard; `getTestDistribution` sample-type percentage calculation |
| `PaymentServiceTest` | `PaymentService` | 4 | 4 | 0 | `createPayment` (confirms `paidAt` set on `PENDING`); `deletePayment` detaches booking before delete; `getInvoiceData` model keys; missing payment throws |
| `SampleServiceTest` | `SampleService` | 3 | 3 | 0 | `createSample` defaults `COLLECTION_PENDING`; `updateSample` to `COLLECTED` updates `collectedAt` & `collectedBy`; missing sample throws |
| `TestResultServiceTest` | `TestResultService` | 3 | 3 | 0 | `saveResultsForTest` marks booking `COMPLETED`; `getResultsGroupedByTest` confirms `determineStatus()` stub returns `"Normal"` for `250 mg/dL`; `deleteResultsForTest` resets booking to `PENDING` & `"NA"` |
| `TestServiceTest` | `TestService` | 2 | 2 | 0 | `createTestWithParameters` links bidirectional references; `updateTest` replaces parameter list |
| `UtilUnitTests` | `DateUtils`, `JwtUtil` | 2 | 2 | 0 | `DateUtils.calculateAge` (null & 25 yrs); `JwtUtil` preserves custom claims & verifies `sub` overwrite defect (`assertNull(parsed.getSubject())`) |
| **Total** | **10 Target Classes** | **34** | **34** | **0** | **100% of executed unit tests passed** |

---

## 2. Coverage & Honesty Statement
- **Code Coverage Percentage**: Not measured with JaCoCo in this assignment; no unmeasured percentage is claimed.
- **Unverified / Untested Unit Classes**: `PatientService`, `PdfService`, `EmailService`, `JwtAuthenticationFilter`, `GlobalExceptionHandler`, and `PatientClientController` currently have no dedicated unit test classes (covered via live API/UI integration tests instead).
