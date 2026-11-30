import json
import urllib.request
import urllib.error
from datetime import datetime

BASE = "http://localhost:8080/api"

def req(method, path, body=None, token=None):
    url = f"{BASE}{path}"
    headers = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        return e.code, raw
    except Exception as e:
        return -1, str(e)

results = []
def log_res(tc_id, method, path, status, body):
    results.append({"tc_id": tc_id, "method": method, "path": path, "status": status, "body": body[:300]})

ts = datetime.now().strftime("%Y%m%d%H%M%S")

# TC-AUTH-01: Duplicate email in patients
s, b = req("POST", "/auth/register/patient", {
    "name": "Dup Test", "gender": "M", "dateOfBirth": "1998-01-01",
    "contactNumber": "9876543210", "email": "ui.browser.20261128190347@example.com",
    "password": "Password@123", "address": "Bengaluru"
})
log_res("TC-AUTH-01", "POST", "/auth/register/patient", s, b)

# TC-AUTH-03: Invalid gender & null DOB
s, b = req("POST", "/auth/register/patient", {
    "name": "Invalid Fields", "gender": "X", "dateOfBirth": None,
    "contactNumber": "9876543210", "email": f"invalid.{ts}@example.com",
    "password": "Password@123", "address": "Bengaluru"
})
log_res("TC-AUTH-03", "POST", "/auth/register/patient", s, b)

# TC-AUTH-04: BVA password lengths 7, 8, 256
for label, pwd in [("len7", "Pass123"), ("len8", "Pass1234"), ("len256", "A" * 256)]:
    s, b = req("POST", "/auth/register/patient", {
        "name": f"BVA {label}", "gender": "M", "dateOfBirth": "1999-02-02",
        "contactNumber": "9876543210", "email": f"bva.{label}.{ts}@example.com",
        "password": pwd, "address": "Bengaluru"
    })
    log_res(f"TC-AUTH-04-{label}", "POST", "/auth/register/patient", s, b)

# TC-AUTH-06: Wrong password & unknown email login
s, b = req("POST", "/auth/login", {"email": "ui.browser.20261128190347@example.com", "password": "WrongPassword!", "userType": "PATIENT"})
log_res("TC-AUTH-06-wrongpwd", "POST", "/auth/login", s, b)
s, b = req("POST", "/auth/login", {"email": f"unknown.{ts}@example.com", "password": "Password@123", "userType": "PATIENT"})
log_res("TC-AUTH-06-unknown", "POST", "/auth/login", s, b)

# TC-AUTH-07: Invalid verification token
s, b = req("GET", "/auth/verify-email?token=invalid-uuid-123")
log_res("TC-AUTH-07", "GET", "/auth/verify-email?token=invalid-uuid-123", s, b)

# TC-AUTH-08: Forgot password (SMTP failure tolerance)
s, b = req("POST", "/auth/forgot-password", {"email": "ui.browser.20261128190347@example.com", "userType": "PATIENT"})
log_res("TC-AUTH-08-forgot", "POST", "/auth/forgot-password", s, b)
s, b = req("POST", "/auth/reset-password", {"token": "invalid-reset-token", "newPassword": "NewPassword@123"})
log_res("TC-AUTH-08-reset-invalid", "POST", "/auth/reset-password", s, b)

# TC-PAT-01: Get patient valid id=8 and invalid id=999999
s, b = req("GET", "/patients/8")
log_res("TC-PAT-01-valid", "GET", "/patients/8", s, b)
s, b = req("GET", "/patients/999999")
log_res("TC-PAT-01-invalid", "GET", "/patients/999999", s, b)

# TC-PAT-04: Unauthenticated Patient Portal endpoints
s, b = req("GET", "/patients/dashboard")
log_res("TC-PAT-04-dashboard", "GET", "/patients/dashboard", s, b)
s, b = req("GET", "/patients/profile")
log_res("TC-PAT-04-profile", "GET", "/patients/profile", s, b)

# TC-BOOK-02: Booking with invalid patientId and null bookingDate
s, b = req("POST", "/bookings", {"patientId": 999999, "bookingDate": "2026-12-01", "status": "PENDING", "testIds": []})
log_res("TC-BOOK-02-bad-patient", "POST", "/bookings", s, b)
s, b = req("POST", "/bookings", {"patientId": 8, "bookingDate": None, "status": "PENDING", "testIds": []})
log_res("TC-BOOK-02-null-date", "POST", "/bookings", s, b)

# TC-REP-02: Unimplemented /api/reports/all
s, b = req("GET", "/reports/all")
log_res("TC-REP-02", "GET", "/reports/all", s, b)

# TC-RBAC-01: Anonymous access to unprotected CRUD endpoints
for ep in ["/patients", "/bookings", "/payments", "/samples", "/bookings/999/results"]:
    s, b = req("GET", ep)
    log_res(f"TC-RBAC-01-{ep}", "GET", ep, s, b)

# TC-UNIMP-01: Probe unimplemented Doctor & Logs endpoints
for ep in ["/doctors", "/prescriptions", "/logs"]:
    s, b = req("GET", ep)
    log_res(f"TC-UNIMP-01-{ep}", "GET", ep, s, b)

print(json.dumps(results, indent=2))
