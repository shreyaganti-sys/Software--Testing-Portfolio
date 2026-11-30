import json
import os
import time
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

STAFF_PW = os.environ.get("STAFF_TEST_PW", "")
PATIENT_PW = os.environ.get("PATIENT_TEST_PW", "")
if not STAFF_PW or not PATIENT_PW:
    raise RuntimeError("Set STAFF_TEST_PW and PATIENT_TEST_PW environment variables.")

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1440,900")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)
results = []

def snap(name):
    p = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    driver.save_screenshot(p)
    return p

def get_console_severe():
    return [l for l in driver.get_log("browser") if l.get("level") == "SEVERE"]

def ui_login(email, password, button_label):
    driver.get(f"{BASE_UI}/login")
    wait.until(EC.presence_of_element_located((By.ID, "email")))
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.XPATH, f"//button[text()='{button_label}']").click()
    driver.find_element(By.XPATH, "//button[@type='submit']").click()

def ui_logout():
    try:
        btn = driver.find_element(By.XPATH, "//button[contains(.,'Logout')]")
        btn.click()
        time.sleep(0.8)
    except Exception:
        driver.execute_script("sessionStorage.clear();")

try:
    # 1. ADMIN UI Login & Navigation (/dashboard, /tests, /bookings)
    ui_login("test.admin@pathlab.local", STAFF_PW, "Staff")
    wait.until(EC.url_contains("/dashboard"))
    time.sleep(1.5)
    errs = get_console_severe()
    sc = snap("16_admin_dashboard")
    body = driver.find_element(By.TAG_NAME, "body").text
    results.append({
        "tc": "UI-RBAC-ADMIN-DASHBOARD",
        "url": driver.current_url,
        "has_error_banner": "Failed to load dashboard data" in body,
        "console_severe": len(errs),
        "screenshot": sc,
        "note": "ADMIN logged in and redirected to /dashboard; recent-activity returned 500 due to duplicate payment DEF-011" if "Failed to load dashboard data" in body else "Dashboard rendered"
    })

    driver.get(f"{BASE_UI}/tests")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Tests Management')]")))
    time.sleep(1.0)
    errs = get_console_severe()
    sc = snap("17_admin_tests_catalog")
    body = driver.find_element(By.TAG_NAME, "body").text
    results.append({
        "tc": "UI-ADMIN-TESTS",
        "url": driver.current_url,
        "shows_cbc": "Complete Blood Count (CBC)" in body,
        "console_severe": len(errs),
        "screenshot": sc
    })

    driver.get(f"{BASE_UI}/bookings")
    time.sleep(1.2)
    errs = get_console_severe()
    sc = snap("18_admin_bookings")
    results.append({
        "tc": "UI-ADMIN-BOOKINGS",
        "url": driver.current_url,
        "console_severe": len(errs),
        "screenshot": sc
    })
    ui_logout()

    # 2. LAB_TECH UI Login & RBAC Navigation
    ui_login("test.labtech@pathlab.local", STAFF_PW, "Staff")
    wait.until(EC.url_contains("/dashboard"))
    time.sleep(1.5)
    errs = get_console_severe()
    sc = snap("19_labtech_redirect_dashboard_denied")
    body = driver.find_element(By.TAG_NAME, "body").text
    results.append({
        "tc": "UI-RBAC-LABTECH-LOGIN",
        "url": driver.current_url,
        "redirected_to_admin_dashboard": "/dashboard" in driver.current_url,
        "dashboard_failed": "Failed to load dashboard data" in body,
        "console_severe": len(errs),
        "screenshot": sc
    })

    driver.get(f"{BASE_UI}/tests")
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Tests Management')]")))
    time.sleep(0.8)
    sc = snap("20_labtech_tests")
    results.append({"tc": "UI-LABTECH-TESTS", "url": driver.current_url, "console_severe": len(get_console_severe()), "screenshot": sc})
    ui_logout()

    # 3. DOCTOR UI Login & RBAC Navigation
    ui_login("test.doctor@pathlab.local", STAFF_PW, "Staff")
    wait.until(EC.url_contains("/dashboard"))
    time.sleep(1.5)
    errs = get_console_severe()
    sc = snap("21_doctor_redirect_dashboard_denied")
    body = driver.find_element(By.TAG_NAME, "body").text
    results.append({
        "tc": "UI-RBAC-DOCTOR-LOGIN",
        "url": driver.current_url,
        "redirected_to_admin_dashboard": "/dashboard" in driver.current_url,
        "dashboard_failed": "Failed to load dashboard data" in body,
        "console_severe": len(errs),
        "screenshot": sc
    })
    ui_logout()

    # 4. PATIENT Portal Check (Patient 9 impacted by DEF-011 duplicate payment on Booking 1)
    ui_login("ui.browser.20261128190347@example.com", PATIENT_PW, "Patient")
    wait.until(EC.url_contains("/patient-client"))
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Welcome back!') or contains(text(),'Failed to load data')]")))
    time.sleep(0.8)
    p9_body = driver.find_element(By.TAG_NAME, "body").text
    sc = snap("22_patient9_def011_cascade")
    results.append({
        "tc": "UI-PATIENT9-PORTAL-DEF011-CASCADE",
        "url": driver.current_url,
        "failed_to_load_data": "Failed to load data" in p9_body,
        "console_severe": len(get_console_severe()),
        "screenshot": sc
    })
    driver.execute_script("sessionStorage.clear();")

    # 5. PATIENT Portal New Booking Modal Check (Patient 8, clean bookings)
    ui_login("phase2.verified.20261128024720@example.com", PATIENT_PW, "Patient")
    wait.until(EC.url_contains("/patient-client"))
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Welcome back!')]")))
    time.sleep(0.8)
    driver.find_element(By.XPATH, "//button[.//span[text()='New Booking']]").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Create New Booking')]")))
    time.sleep(0.5)
    modal_text = driver.find_element(By.TAG_NAME, "body").text
    sc = snap("23_patient8_new_booking_modal")
    results.append({
        "tc": "UI-PATIENT8-NEW-BOOKING-MODAL",
        "url": driver.current_url,
        "shows_cbc_option": "Complete Blood Count (CBC)" in modal_text,
        "shows_lipid_option": "Lipid Profile" in modal_text,
        "console_severe": len(get_console_severe()),
        "screenshot": sc
    })

finally:
    driver.quit()

print(json.dumps(results, indent=2))
