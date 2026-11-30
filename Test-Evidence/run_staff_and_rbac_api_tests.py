import json
import os
import urllib.request
import urllib.error
from datetime import datetime

BASE = "http://localhost:8080/api"
STAFF_PW = os.environ.get("STAFF_TEST_PW", "")
PATIENT_PW = os.environ.get("PATIENT_TEST_PW", "")
if not STAFF_PW or not PATIENT_PW:
    raise RuntimeError("Set STAFF_TEST_PW and PATIENT_TEST_PW environment variables before running.")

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
        with urllib.request.urlopen(r, timeout=15) as resp:
            raw_bytes = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            if "application/pdf" in ctype:
                preview = f"<PDF bytes={len(raw_bytes)}, header={raw_bytes[:8].decode('latin1', errors='replace')}>"
            else:
                preview = raw_bytes.decode("utf-8", errors="replace")
            return resp.status, ctype, preview
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        return e.code, e.headers.get("Content-Type", ""), raw
    except Exception as e:
        return -1, "", str(e)

records = []
def rec(tc_id, method, path, status, body_or_note):
    records.append({
        "tc_id": tc_id,
        "method": method,
        "path": path,
        "status": status,
        "response_preview": str(body_or_note)[:350],
    })

def login(email, password, user_type):
    s, _, b = req("POST", "/auth/login", {"email": email, "password": password, "userType": user_type})
    data = json.loads(b) if s == 200 else {}
    return s, data.get("accessToken"), b

# 1. Logins for all 4 roles
s_adm, adm_tok, b_adm = login("test.admin@pathlab.local", STAFF_PW, "USER")
rec("ROLE-LOGIN-ADMIN", "POST", "/auth/login", s_adm, "JWT issued" if adm_tok else b_adm)

s_lab, lab_tok, b_lab = login("test.labtech@pathlab.local", STAFF_PW, "USER")
rec("ROLE-LOGIN-LAB_TECH", "POST", "/auth/login", s_lab, "JWT issued" if lab_tok else b_lab)

s_doc, doc_tok, b_doc = login("test.doctor@pathlab.local", STAFF_PW, "USER")
rec("ROLE-LOGIN-DOCTOR", "POST", "/auth/login", s_doc, "JWT issued" if doc_tok else b_doc)

s_pat, pat_tok, b_pat = login("ui.browser.20261128190347@example.com", PATIENT_PW, "PATIENT")
rec("ROLE-LOGIN-PATIENT", "POST", "/auth/login", s_pat, "JWT issued" if pat_tok else b_pat)

# 2. TC-AUTH-02 & TC-AUTH-05: Staff registration rules
s, _, b = req("POST", "/auth/register/user", {
    "name": "Dup Cross Table", "email": "ui.browser.20261128190347@example.com",
    "password": STAFF_PW, "role": "LAB_TECH"
})
rec("TC-AUTH-02", "POST", "/auth/register/user", s, b)

ts = datetime.now().strftime("%Y%m%d%H%M%S")
s, _, b = req("POST", "/auth/register/user", {
    "name": "No Admin Creds", "email": f"unauth.staff.{ts}@example.com",
    "password": STAFF_PW, "role": "LAB_TECH"
})
rec("TC-AUTH-05-no-admin-creds", "POST", "/auth/register/user", s, b)

s, _, b = req("POST", "/auth/register/user", {
    "name": "Non-Admin Authorizer", "email": f"nonadmin.auth.{ts}@example.com",
    "password": STAFF_PW, "role": "LAB_TECH",
    "adminEmail": "test.labtech@pathlab.local", "adminPassword": STAFF_PW
})
rec("TC-AUTH-05-non-admin-authorizer", "POST", "/auth/register/user", s, b)

# 3. TC-PAT-02 & TC-PAT-03: Staff Patient CRUD + Role Checks
temp_pat_email = f"staff.created.{ts}@example.com"
s, _, b = req("POST", "/patients", {
    "name": "Staff Created Patient", "gender": "F", "dateOfBirth": "2000-01-10",
    "contactNumber": "9876543000", "email": temp_pat_email,
    "password": STAFF_PW, "address": "Yeshwanthpur, Bengaluru"
}, token=lab_tok)
rec("TC-PAT-02", "POST", "/patients (LAB_TECH)", s, b)
temp_pat_id = json.loads(b).get("id") if s == 201 else None

if temp_pat_id:
    s, _, b = req("PUT", f"/patients/{temp_pat_id}", {
        "name": "Staff Created Patient", "gender": "F", "dateOfBirth": "2000-01-10",
        "contactNumber": "9876543000", "email": temp_pat_email, "address": "Updated Test Addr"
    }, token=doc_tok)
    rec("TC-PAT-03-update-doctor", "PUT", f"/patients/{temp_pat_id} (DOCTOR)", s, b)

    s, _, b = req("DELETE", f"/patients/{temp_pat_id}", token=doc_tok)
    rec("TC-PAT-03-delete-doctor-denied", "DELETE", f"/patients/{temp_pat_id} (DOCTOR)", s, b)

    s, _, b = req("DELETE", f"/patients/{temp_pat_id}", token=adm_tok)
    rec("TC-PAT-03-delete-admin", "DELETE", f"/patients/{temp_pat_id} (ADMIN)", s, b)

    s, _, b = req("GET", f"/patients/{temp_pat_id}")
    rec("TC-PAT-03-get-after-delete", "GET", f"/patients/{temp_pat_id}", s, b)

# 4. TC-TEST-01..04: Lab Test Catalog CRUD + Role Checks
s, _, b = req("POST", "/tests", {
    "testName": "Complete Blood Count (CBC)",
    "description": "Red/white blood cells and hemoglobin panel",
    "sampleType": "BLOOD",
    "price": 450.00,
    "parameters": [
        {"name": "Hemoglobin", "unit": "g/dL", "refRangeMale": "13.5-17.5", "refRangeFemale": "12.0-15.5", "refRangeChild": "11.5-15.5"},
        {"name": "WBC Count", "unit": "cells/uL", "refRangeMale": "4500-11000", "refRangeFemale": "4500-11000", "refRangeChild": "5000-13000"}
    ]
}, token=adm_tok)
rec("TC-TEST-01-create", "POST", "/tests (ADMIN)", s, b)
cbc_obj = json.loads(b) if s == 201 else {}
cbc_id = cbc_obj.get("id")
cbc_params = cbc_obj.get("parameters", [])

if cbc_id:
    s, _, b = req("GET", f"/tests/parameters/{cbc_id}")
    rec("TC-TEST-01-params", "GET", f"/tests/parameters/{cbc_id}", s, b)

s, _, b = req("POST", "/tests", {
    "testName": "Invalid Zero Test", "description": "Bad test", "sampleType": "BLOOD", "price": 0.00, "parameters": []
}, token=lab_tok)
rec("TC-TEST-02-invalid", "POST", "/tests (LAB_TECH, price=0, 0 params)", s, b)

s, _, b = req("POST", "/tests", {
    "testName": "Lipid Profile", "description": "Cholesterol & Triglycerides",
    "sampleType": "BLOOD", "price": 600.00,
    "parameters": [{"name": "Total Cholesterol", "unit": "mg/dL", "refRangeMale": "<200", "refRangeFemale": "<200", "refRangeChild": "<170"}]
}, token=lab_tok)
lipid_id = json.loads(b).get("id") if s == 201 else None

if cbc_id:
    s, _, b = req("PUT", f"/tests/{cbc_id}", {
        "testName": "Complete Blood Count (CBC)",
        "description": "Updated CBC hematology panel",
        "sampleType": "BLOOD",
        "price": 500.00,
        "parameters": [
            {"name": "Hemoglobin", "unit": "g/dL", "refRangeMale": "13.5-17.5", "refRangeFemale": "12.0-15.5", "refRangeChild": "11.5-15.5"},
            {"name": "WBC Count", "unit": "cells/uL", "refRangeMale": "4500-11000", "refRangeFemale": "4500-11000", "refRangeChild": "5000-13000"}
        ]
    }, token=doc_tok)
    rec("TC-TEST-03-update-doctor", "PUT", f"/tests/{cbc_id} (DOCTOR)", s, b)
    # Re-fetch updated parameters so parameterIds match new rows
    _, _, p_raw = req("GET", f"/tests/parameters/{cbc_id}")
    cbc_params = json.loads(p_raw) if p_raw.startswith("[") else cbc_params

# Disposable test for TC-TEST-04 DELETE checks
s, _, b = req("POST", "/tests", {
    "testName": "Disposable Urine Check", "description": "Temp", "sampleType": "URINE", "price": 100.00,
    "parameters": [{"name": "pH", "unit": "", "refRangeMale": "4.5-8.0", "refRangeFemale": "4.5-8.0", "refRangeChild": "4.5-8.0"}]
}, token=adm_tok)
disp_test_id = json.loads(b).get("id") if s == 201 else None
if disp_test_id:
    s, _, b = req("DELETE", f"/tests/{disp_test_id}", token=doc_tok)
    rec("TC-TEST-04-delete-doctor-denied", "DELETE", f"/tests/{disp_test_id} (DOCTOR)", s, b)
    s, _, b = req("DELETE", f"/tests/{disp_test_id}", token=adm_tok)
    rec("TC-TEST-04-delete-admin", "DELETE", f"/tests/{disp_test_id} (ADMIN)", s, b)

# 5. TC-BOOK-01..03: Bookings + Auto-Generated Sample & Payment + Update Sync Check
# Use patient id 9 (ui.browser.20261128190347@example.com)
s, _, b = req("GET", "/patients/profile", token=pat_tok)
pat_id = json.loads(b).get("id") if s == 200 else 9

booking_id = None
sample_id = None
payment_id = None
if cbc_id:
    s, _, b = req("POST", "/bookings", {
        "patientId": pat_id, "bookingDate": "2026-12-01", "status": "PENDING",
        "testIds": [cbc_id], "notes": "Morning fasting sample"
    }, token=pat_tok)
    rec("TC-BOOK-01-create", "POST", "/bookings (PATIENT)", s, b)
    bk_obj = json.loads(b) if s == 201 else {}
    booking_id = bk_obj.get("id")

    if booking_id:
        _, _, bk_detail_raw = req("GET", f"/bookings/{booking_id}")
        bk_detail = json.loads(bk_detail_raw)
        samples_list = bk_detail.get("samples", [])
        sample_id = samples_list[0].get("id") if samples_list else None
        payment_obj = bk_detail.get("payment")
        payment_id = payment_obj.get("id") if payment_obj else None
        rec("TC-BOOK-01-verify-auto-records", "GET", f"/bookings/{booking_id}", 200,
            f"samples={len(samples_list)}, sample_status={samples_list[0].get('status') if samples_list else None}, payment_amount={payment_obj.get('amount') if payment_obj else None}, payment_status={payment_obj.get('status') if payment_obj else None}")

# Retest TC-BOOK-02
s, _, b = req("POST", "/bookings", {"patientId": 999999, "bookingDate": "2026-12-01", "status": "PENDING", "testIds": []})
rec("TC-BOOK-02-retest-bad-patient", "POST", "/bookings", s, b)
s, _, b = req("POST", "/bookings", {"patientId": pat_id, "bookingDate": None, "status": "PENDING", "testIds": []})
rec("TC-BOOK-02-retest-null-date", "POST", "/bookings", s, b)

# TC-BOOK-03: Update booking tests adding lipid_id -> inspect whether sample & payment sync
if booking_id and lipid_id:
    s, _, b = req("PUT", f"/bookings/{booking_id}", {
        "bookingDate": "2026-12-02", "status": "PENDING", "testIds": [cbc_id, lipid_id]
    }, token=lab_tok)
    rec("TC-BOOK-03-update", "PUT", f"/bookings/{booking_id} (LAB_TECH)", s, b)
    _, _, bk_after_raw = req("GET", f"/bookings/{booking_id}")
    bk_after = json.loads(bk_after_raw)
    rec("TC-BOOK-03-sync-check", "GET", f"/bookings/{booking_id}", 200,
        f"bookingTests={len(bk_after.get('bookingTests', []))}, samples={len(bk_after.get('samples', []))}, payment_amount={bk_after.get('payment', {}).get('amount')}")

# 6. TC-SAMP-01 & TC-SAMP-02: Sample Lifecycle & Invalid Backward Transition
# Find lab_tech userId from samples/login? We know lab_tech was inserted after admin -> query or omit collectedBy if unknown, or check via test results
if sample_id:
    for st in ["COLLECTED", "IN_TRANSIT", "RECEIVED", "TESTED"]:
        s, _, b = req("PUT", f"/samples/{sample_id}", {"status": st, "notes": f"Moved to {st}"}, token=lab_tok)
        rec(f"TC-SAMP-01-{st}", "PUT", f"/samples/{sample_id} (LAB_TECH)", s, b)

# Create a manual disposable sample for TC-SAMP-02 invalid transition check
if booking_id and lipid_id:
    s, _, b = req("POST", "/samples", {"bookingId": booking_id, "testId": lipid_id, "notes": "Manual check"}, token=lab_tok)
    rec("TC-SAMP-MANUAL-CREATE", "POST", "/samples (LAB_TECH)", s, b)
    man_sample_id = json.loads(b).get("id") if s == 200 else None
    if man_sample_id:
        req("PUT", f"/samples/{man_sample_id}", {"status": "DISCARDED", "notes": "Damaged"}, token=lab_tok)
        s, _, b = req("PUT", f"/samples/{man_sample_id}", {"status": "TESTED", "notes": "Invalid backward transition"}, token=lab_tok)
        rec("TC-SAMP-02-discarded-to-tested", "PUT", f"/samples/{man_sample_id} (LAB_TECH)", s, b)

# 7. TC-RES-01, TC-RES-02, TC-REP-01: Test Results & PDF Report
# Look up labtech userId cleanly via dev endpoint or test
_, _, dev_lab_raw = req("GET", "/auth/dev/verification-token?email=test.labtech@pathlab.local&userType=USER")
# Note dev_staff_setup had no verification token, so let's find lab_tech id from JWT claims by decoding base64!
import base64
payload_b64 = lab_tok.split(".")[1]
payload_b64 += "=" * (-len(payload_b64) % 4)
lab_user_id = json.loads(base64.urlsafe_b64decode(payload_b64).decode()).get("refId")

if booking_id and cbc_id and cbc_params:
    param_entries = [{"parameterId": p["id"], "value": "25.0" if i == 0 else "15000"} for i, p in enumerate(cbc_params)]
    s, _, b = req("POST", f"/bookings/{booking_id}/tests/{cbc_id}/results", {
        "enteredBy": lab_user_id,
        "interpretation": "Out-of-range test value check",
        "results": param_entries
    }, token=lab_tok)
    rec("TC-RES-01-save", "POST", f"/bookings/{booking_id}/tests/{cbc_id}/results", s, b)

    s, _, b = req("GET", f"/bookings/{booking_id}/results")
    rec("TC-RES-01-get-grouped", "GET", f"/bookings/{booking_id}/results", s, b)

    s, ct, b = req("GET", f"/bookings/{booking_id}/results/pdf")
    rec("TC-REP-01-pdf", "GET", f"/bookings/{booking_id}/results/pdf", s, f"content-type={ct}, {b}")

    # TC-RES-02: Update then test delete & re-save on a second disposable test or check update+delete+resave
    upd_entries = [{"parameterId": p["id"], "value": "14.2" if i == 0 else "7200"} for i, p in enumerate(cbc_params)]
    s, _, b = req("PUT", f"/bookings/{booking_id}/tests/{cbc_id}/results", {
        "enteredBy": lab_user_id, "interpretation": "Updated normal values", "results": upd_entries
    }, token=lab_tok)
    rec("TC-RES-02-update", "PUT", f"/bookings/{booking_id}/tests/{cbc_id}/results", s, b)

    s, _, b = req("DELETE", f"/bookings/{booking_id}/tests/{cbc_id}/results", token=lab_tok)
    rec("TC-RES-02-delete", "DELETE", f"/bookings/{booking_id}/tests/{cbc_id}/results", s, b)
    _, _, bk_post_del = req("GET", f"/bookings/{booking_id}")
    rec("TC-RES-02-booking-reset-check", "GET", f"/bookings/{booking_id}", 200,
        f"bookingStatusAfterDelete={json.loads(bk_post_del).get('status')}")

    # Re-save results so booking remains COMPLETED for Dashboard & UI screenshots
    req("POST", f"/bookings/{booking_id}/tests/{cbc_id}/results", {
        "enteredBy": lab_user_id, "interpretation": "Verified normal CBC values", "results": upd_entries
    }, token=lab_tok)

# 8. TC-PAY-01 & TC-PAY-02: Payment Update, Duplicate Payment & PDF Invoice
if payment_id:
    s, _, b = req("PUT", f"/payments/{payment_id}", {"amount": 500.00, "paymentStatus": "PAID"}, token=adm_tok)
    rec("TC-PAY-01-update-paid", "PUT", f"/payments/{payment_id} (ADMIN)", s, b)

    s, ct, b = req("GET", f"/payments/{payment_id}/invoice/pdf")
    rec("TC-PAY-01-invoice-pdf", "GET", f"/payments/{payment_id}/invoice/pdf", s, f"content-type={ct}, {b}")

    s, _, b = req("POST", "/payments", {"bookingId": booking_id, "amount": 100.00, "paymentStatus": "PENDING"}, token=adm_tok)
    rec("TC-PAY-02-duplicate-payment", "POST", "/payments (ADMIN)", s, b)

# 9. TC-DASH-01 & TC-RBAC-02: Admin Dashboard & Cross-Role RBAC Matrix
for ep in ["/dashboard/stats", "/dashboard/monthly-bookings?months=6", "/dashboard/test-distribution", "/dashboard/recent-activity?limit=10"]:
    s, _, b = req("GET", ep, token=adm_tok)
    rec(f"TC-DASH-01-{ep}", "GET", f"{ep} (ADMIN)", s, b)

for rname, tok in [("LAB_TECH", lab_tok), ("DOCTOR", doc_tok), ("PATIENT", pat_tok), ("ANONYMOUS", None)]:
    s, _, b = req("GET", "/dashboard/stats", token=tok)
    rec(f"TC-RBAC-02-dashboard-{rname}", "GET", f"/dashboard/stats ({rname})", s, b)

# Retest anonymous permitAll endpoints
for ep in ["/patients", "/bookings", "/payments", "/samples"]:
    s, _, b = req("GET", ep)
    rec(f"TC-RBAC-01-retest-{ep}", "GET", f"{ep} (ANONYMOUS)", s, f"HTTP {s}, body_len={len(b)}")

# Cross-role RBAC checks on protected vs unprotected write endpoints
s, _, b = req("POST", "/tests", {
    "testName": "Patient Unauthorized Test", "sampleType": "BLOOD", "price": 100.00,
    "parameters": [{"name": "X", "unit": "u"}]
}, token=pat_tok)
rec("TC-RBAC-PATIENT-CREATE-TEST", "POST", "/tests (PATIENT)", s, b)

if payment_id:
    s, _, b = req("DELETE", f"/payments/{payment_id}", token=doc_tok)
    rec("TC-RBAC-DOCTOR-DELETE-PAYMENT", "DELETE", f"/payments/{payment_id} (DOCTOR)", s, b)
    s, _, b = req("DELETE", f"/payments/{payment_id}", token=pat_tok)
    rec("TC-RBAC-PATIENT-DELETE-PAYMENT", "DELETE", f"/payments/{payment_id} (PATIENT)", s, b)
    # Test unprotected PUT /payments/{id} as PATIENT!
    s, _, b = req("PUT", f"/payments/{payment_id}", {"amount": 500.00, "paymentStatus": "PAID"}, token=pat_tok)
    rec("TC-RBAC-PATIENT-PUT-PAYMENT", "PUT", f"/payments/{payment_id} (PATIENT - unprotected)", s, b)

if booking_id and cbc_id and cbc_params:
    s, _, b = req("GET", f"/bookings/{booking_id}/results")
    rec("TC-RBAC-ANON-GET-RESULTS", "GET", f"/bookings/{booking_id}/results (ANONYMOUS)", s, b)

print(json.dumps(records, indent=2))
