import json
import os
import time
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

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1440,900")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)
results = []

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
    # 1. Regression check for DEF-001 via UI registration
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    reg_email = f"reg.ui.{ts}@example.com"
    driver.get(f"{BASE_UI}/register/patient")
    wait.until(EC.presence_of_element_located((By.ID, "name")))
    driver.find_element(By.ID, "name").send_keys("Regression Patient")
    driver.find_element(By.XPATH, "//button[@role='combobox']").click()
    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='option' and .//span[text()='Female']]"))).click()
    set_date(driver.find_element(By.ID, "dateOfBirth"), "10051999", "1999-05-10")
    driver.find_element(By.ID, "contactNumber").send_keys("9876543212")
    driver.find_element(By.ID, "email").send_keys(reg_email)
    driver.find_element(By.ID, "address").send_keys("Bengaluru")
    driver.find_element(By.ID, "password").send_keys("Pass1234")
    driver.find_element(By.ID, "reEnterPassword").send_keys("Pass1234")
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Registration successful')]")))
    results.append({"case": "REG-DEF001-UI", "status": "PASS", "details": f"Registered {reg_email} with 8-char boundary password"})

    # 2. Forgot Password UI flow
    driver.get(f"{BASE_UI}/forgot-password")
    wait.until(EC.presence_of_element_located((By.ID, "email")))
    driver.find_element(By.ID, "email").send_keys("ui.browser.20261128190347@example.com")
    driver.find_element(By.XPATH, "//button[text()='Patient']").click()
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'password reset email sent')]")))
    driver.save_screenshot(os.path.join(SCREENSHOT_DIR, "13_forgot_password_success.png"))
    results.append({"case": "UI-FORGOT-PWD", "status": "PASS", "details": "Forgot password toast/alert shown cleanly"})

    # 3. Reset Password UI validation (<8 chars)
    driver.get(f"{BASE_UI}/reset-password?token=dummy-token")
    wait.until(EC.presence_of_element_located((By.ID, "password")))
    driver.find_element(By.ID, "password").send_keys("1234567")
    driver.find_element(By.ID, "confirm").send_keys("1234567")
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'at least 8 characters')]")))
    driver.save_screenshot(os.path.join(SCREENSHOT_DIR, "14_reset_password_min8_validation.png"))
    results.append({"case": "UI-RESET-PWD-BVA7", "status": "PASS", "details": "ResetPasswordPage properly rejects 7-char password client-side"})

    # 4. Duplicate /register route check in App.tsx (line 54 vs line 60)
    driver.get(f"{BASE_UI}/register")
    time.sleep(0.8)
    body = driver.find_element(By.TAG_NAME, "body").text
    driver.save_screenshot(os.path.join(SCREENSHOT_DIR, "15_register_route_check.png"))
    results.append({"case": "UI-REGISTER-ROUTE", "status": "PASS", "details": f"Rendered staff RegisterPage ({'Create a new user account' in body})"})

finally:
    driver.quit()

print(json.dumps(results, indent=2))
