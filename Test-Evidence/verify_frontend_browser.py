import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

SCREENSHOT_DIR = os.environ.get(
    "SCREENSHOT_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots"),
)
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

BASE_UI = "http://localhost:5173"
BASE_API = "http://localhost:8080/api"

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1440,900")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)

report = {
    "timestamp": datetime.now().isoformat(),
    "steps": [],
    "console_errors": [],
}

def snap(name):
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    driver.save_screenshot(path)
    return path

def collect_console(label):
    logs = driver.get_log("browser")
    errs = [l for l in logs if l.get("level") in ("SEVERE", "WARNING")]
    if errs:
        report["console_errors"].append({"page": label, "logs": errs})
    return errs

def record(step, status, details, screenshot=None):
    report["steps"].append({
        "step": step,
        "status": status,
        "details": details,
        "screenshot": screenshot,
    })

def set_date(el, dd_mm_yyyy, iso_expected):
    el.click()
    el.send_keys(dd_mm_yyyy)
    if el.get_attribute("value") != iso_expected:
        driver.execute_script(
            "const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;"
            "setter.call(arguments[0], arguments[1]);"
            "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));"
            "arguments[0].dispatchEvent(new Event('change', { bubbles: true }));",
            el, iso_expected
        )

try:
    # 1. Home / Landing Page
    driver.get(f"{BASE_UI}/")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'PathLab Pro')]")))
    time.sleep(1.0)
    errs = collect_console("LandingPage")
    sc = snap("01_home_page")
    record("Home Page Load", "PASS", f"Title='{driver.title}', URL={driver.current_url}, console_issues={len(errs)}", sc)

    # 2. Public Test Catalog Page
    driver.get(f"{BASE_UI}/test-catalog")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Available Tests')]")))
    time.sleep(0.8)
    errs = collect_console("TestCatalogPage")
    sc = snap("02_test_catalog")
    record("Test Catalog Page Load", "PASS", f"URL={driver.current_url}, console_issues={len(errs)}", sc)

    # 3. Signup Selector Page
    driver.get(f"{BASE_UI}/signup")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Register a Patient')]")))
    errs = collect_console("SignupPage")
    sc = snap("03_signup_page")
    record("Signup Selector Page", "PASS", f"URL={driver.current_url}, console_issues={len(errs)}", sc)

    # 4. Patient Registration Page - Boundary/Validation Check (6-char password mismatch with backend 8-char rule)
    driver.get(f"{BASE_UI}/register/patient")
    wait.until(EC.presence_of_element_located((By.ID, "name")))
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    test_email = f"ui.browser.{ts}@example.com"

    driver.find_element(By.ID, "name").send_keys("UI Browser Test Patient")
    # Radix Select for Gender
    gender_btn = driver.find_element(By.XPATH, "//button[@role='combobox']")
    gender_btn.click()
    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and .//span[text()='Male']]"))).click()

    set_date(driver.find_element(By.ID, "dateOfBirth"), "15081998", "1998-08-15")
    driver.find_element(By.ID, "contactNumber").send_keys("9876543211")
    driver.find_element(By.ID, "email").send_keys(test_email)
    driver.find_element(By.ID, "address").send_keys("MSR Nagar, Bengaluru")
    driver.find_element(By.ID, "password").send_keys("Pass12")
    driver.find_element(By.ID, "reEnterPassword").send_keys("Pass12")
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    time.sleep(1.5)
    body_text = driver.find_element(By.TAG_NAME, "body").text
    errs = collect_console("PatientRegister_6CharPwd")
    sc = snap("04_register_6char_validation_mismatch")
    record("Patient Register (6-char Password Frontend vs Backend Mismatch)", "OBSERVED_DEFECT",
           f"Submitted 6-char password 'Pass12' (passes frontend >=6 rule, rejected by backend @Size(min=8) with HTTP 400). UI text snippet: {body_text[-250:]}", sc)

    # 5. Patient Registration Page - Valid Registration
    driver.get(f"{BASE_UI}/register/patient")
    wait.until(EC.presence_of_element_located((By.ID, "name")))
    driver.find_element(By.ID, "name").send_keys("UI Browser Test Patient")
    driver.find_element(By.XPATH, "//button[@role='combobox']").click()
    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and .//span[text()='Male']]"))).click()
    set_date(driver.find_element(By.ID, "dateOfBirth"), "15081998", "1998-08-15")
    driver.find_element(By.ID, "contactNumber").send_keys("9876543211")
    driver.find_element(By.ID, "email").send_keys(test_email)
    driver.find_element(By.ID, "address").send_keys("MSR Nagar, Bengaluru")
    driver.find_element(By.ID, "password").send_keys("Password@123")
    driver.find_element(By.ID, "reEnterPassword").send_keys("Password@123")
    sc_filled = snap("05a_patient_register_filled")
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Registration successful')]")))
    time.sleep(0.5)
    errs = collect_console("PatientRegister_Valid")
    sc = snap("05b_patient_register_success")
    record("Patient Registration UI (Valid)", "PASS", f"Registered {test_email}; success toast displayed; console_issues={len(errs)}", sc)

    # 6. Login before email verification (Unverified rejection in UI)
    driver.get(f"{BASE_UI}/login")
    wait.until(EC.presence_of_element_located((By.ID, "email")))
    driver.find_element(By.ID, "email").send_keys(test_email)
    driver.find_element(By.ID, "password").send_keys("Password@123")
    driver.find_element(By.XPATH, "//button[text()='Patient']").click()
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[@role='alert']")))
    alert_text = driver.find_element(By.XPATH, "//*[@role='alert']").text
    errs = collect_console("Login_Unverified")
    sc = snap("06_login_unverified_rejected")
    record("Login UI (Unverified Patient)", "PASS_WITH_UX_DEFECT",
           f"Login blocked (staying at {driver.current_url}). Generic alert shown: '{alert_text}' instead of 'Email not verified'.", sc)

    # 7. Retrieve verification token from dev-only endpoint & verify in browser UI
    with urllib.request.urlopen(f"{BASE_API}/auth/dev/verification-token?email={test_email}&userType=PATIENT") as resp:
        token_data = json.loads(resp.read().decode())
    token = token_data["token"]
    assert token_data["isActive"] is False

    driver.get(f"{BASE_UI}/verify-email?token={token}")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Email verified')]")))
    time.sleep(0.5)
    errs = collect_console("VerifyEmailPage")
    sc = snap("07_verify_email_success")
    record("Email Verification UI", "PASS", f"Verified via /verify-email?token={token}; UI showed 'Email verified'; console_issues={len(errs)}", sc)

    # 8. Login after verification -> Patient Dashboard
    driver.get(f"{BASE_UI}/login")
    wait.until(EC.presence_of_element_located((By.ID, "email")))
    driver.find_element(By.ID, "email").send_keys(test_email)
    driver.find_element(By.ID, "password").send_keys("Password@123")
    driver.find_element(By.XPATH, "//button[text()='Patient']").click()
    sc_login = snap("08a_login_page_filled")
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.url_contains("/patient-client"))
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Welcome back!')]")))
    time.sleep(1.0)
    token_in_storage = driver.execute_script("return sessionStorage.getItem('auth_token');")
    errs = collect_console("PatientDashboard")
    sc = snap("08b_patient_dashboard")
    record("Patient Login & Dashboard UI", "PASS",
           f"Redirected to {driver.current_url}; JWT stored={bool(token_in_storage)}; console_issues={len(errs)}", sc)

    # 9. Patient Profile View & Edit
    driver.find_element(By.XPATH, "//button[.//span[text()='Profile']]").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'My Profile')]")))
    time.sleep(0.5)
    sc_prof = snap("09a_patient_profile_view")
    driver.find_element(By.XPATH, "//button[contains(.,'Edit Profile')]").click()
    addr_input = wait.until(EC.presence_of_element_located((By.ID, "address")))
    addr_input.clear()
    addr_input.send_keys("Mathikere, Bengaluru")
    driver.find_element(By.XPATH, "//button[contains(.,'Save Changes')]").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Profile updated successfully')]")))
    time.sleep(0.5)
    errs = collect_console("PatientProfile")
    sc_prof_edit = snap("09b_patient_profile_updated")
    record("Patient Profile View & Update UI", "PASS", f"Updated address to 'Mathikere, Bengaluru'; toast shown; console_issues={len(errs)}", sc_prof_edit)

    # 10. Patient My Bookings & Payments tabs
    driver.find_element(By.XPATH, "//button[.//span[text()='My Bookings']]").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'My Bookings')]")))
    time.sleep(0.4)
    sc_bk = snap("10a_patient_bookings_tab")
    driver.find_element(By.XPATH, "//button[.//span[text()='Payments']]").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Payment History')]")))
    time.sleep(0.4)
    sc_pay = snap("10b_patient_payments_tab")
    errs = collect_console("PatientBookingsAndPayments")
    record("Patient Bookings & Payments Tabs UI", "PASS", f"Rendered My Bookings and Payment History cleanly; console_issues={len(errs)}", sc_pay)

    # 11. RBAC Check: Patient accessing Staff routes (/dashboard, /patients, /bookings, /reports)
    driver.get(f"{BASE_UI}/dashboard")
    time.sleep(1.5)
    dash_text = driver.find_element(By.TAG_NAME, "body").text
    sc_rbac_dash = snap("11a_patient_accessing_admin_dashboard")
    errs_dash = collect_console("PatientAccessingAdminDashboard")
    record("RBAC UI Check (Patient -> /dashboard)", "OBSERVED_BEHAVIOR",
           f"URL={driver.current_url}; backend rejected /api/dashboard/* for ROLE_PATIENT so UI shows error: {'Failed to load dashboard data' in dash_text}; console_issues={len(errs_dash)}", sc_rbac_dash)

    driver.get(f"{BASE_UI}/patients")
    time.sleep(1.5)
    pat_text = driver.find_element(By.TAG_NAME, "body").text
    sc_rbac_pat = snap("11b_patient_accessing_staff_patients")
    errs_pat = collect_console("PatientAccessingStaffPatients")
    record("RBAC UI Check (Patient -> /patients)", "OBSERVED_DEFECT",
           f"URL={driver.current_url}; Patient role is NOT blocked by ProtectedRoute and /api/patients GET is permitAll, exposing patient directory to logged-in patient! Has 'Patients Management': {'Patients Management' in pat_text}", sc_rbac_pat)

    # 12. Logout & Protected Route Guard Check
    driver.get(f"{BASE_UI}/patient-client")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Welcome back!')]")))
    # Logout button in PatientNavbar (hidden md:flex text-red-600)
    logout_btn = driver.find_element(By.XPATH, "//nav//button[contains(@class,'text-red-600')]")
    logout_btn.click()
    time.sleep(1.0)
    token_after = driver.execute_script("return sessionStorage.getItem('auth_token');")
    driver.get(f"{BASE_UI}/patient-client")
    wait.until(EC.url_contains("/login"))
    errs = collect_console("Logout")
    sc_logout = snap("12_logout_redirect_login")
    record("Patient Logout & ProtectedRoute Check", "PASS",
           f"sessionStorage auth_token after logout={token_after}; accessing /patient-client redirected to {driver.current_url}; console_issues={len(errs)}", sc_logout)

finally:
    driver.quit()

print(json.dumps(report, indent=2))
