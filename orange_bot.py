import os, time, requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ===== ENV =====
LOGIN = os.getenv("ORANGE_LOGIN")
PASSWORD = os.getenv("ORANGE_PASSWORD")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

SCREENSHOT = "/data/orange_login.png"

def accept_cookies(driver):
    try:
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "didomi-notice-agree-button"))
        ).click()
        print("🍪 Cookies accepted")
    except:
        print("🍪 No cookies popup")

# ===== TELEGRAM SEND TEXT =====
def tg_send(msg):
    print("TG:", msg)
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": msg},
        timeout=10
    )

# ===== TELEGRAM SEND PHOTO =====
def tg_photo(path, caption=""):
    with open(path, "rb") as f:
        requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
            data={"chat_id": CHAT_ID, "caption": caption},
            files={"photo": f},
            timeout=20
        )

# ===== WAIT SMS FROM TELEGRAM =====
def wait_sms(timeout=600):
    print("📡 Waiting NEW SMS from Telegram...")

    start_ts = int(time.time())
    offset = None
    start = time.time()

    # flush backlog
    requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset=999999999")

    while time.time() - start < timeout:
        url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
        if offset:
            url += f"?offset={offset}"

        data = requests.get(url, timeout=10).json()

        for item in data.get("result", []):
            offset = item["update_id"] + 1
            msg = item.get("message", {})
            text = msg.get("text", "").strip()
            chat = msg.get("chat", {}).get("id")
            msg_time = msg.get("date", 0)

            print(f"[TG DEBUG] {msg_time} chat={chat} text={text}")

            # ignore old messages
            if msg_time < start_ts:
                continue

            # filter chat
            if CHAT_ID and str(chat) != str(CHAT_ID):
                continue

            # accept 6 digit code
            if text.isdigit() and len(text) == 6:
                print("✅ NEW SMS CODE:", text)
                return text

        time.sleep(2)

    return None


# ===== ENTER SMS CODE =====
def enter_sms_code(driver, sms_code):
    print("➡ Wpisuję kod SMS:", sms_code)
    wait = WebDriverWait(driver, 60)

    otp_input = wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="input-otp"]'))
    )

    otp_input.click()
    time.sleep(1)
    otp_input.clear()

    # human typing
    for c in sms_code:
        otp_input.send_keys(c)
        time.sleep(0.25)

    # force React update
    driver.execute_script("arguments[0].dispatchEvent(new Event('input'));", otp_input)
    driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", otp_input)
    otp_input.send_keys(Keys.TAB)

    print("⏳ czekam aż przycisk się aktywuje...")
    time.sleep(2)

    submit_btn = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-test-id="button-submit"]'))
    )
    driver.execute_script("arguments[0].click();", submit_btn)


# ===== TRUST DEVICE =====
def trust_device(driver):
    print("🔐 Sprawdzam popup zaufanego urządzenia...")
    wait = WebDriverWait(driver, 20)

    try:
        trust_btn = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-test-id="button-add-device"]'))
        )
        print("✅ Dodaję urządzenie do zaufanych")
        driver.execute_script("arguments[0].click();", trust_btn)
        return True

    except Exception as e:
        print("ℹ️ Brak popup trust device:", e)

        # fallback: login once
        try:
            once_btn = driver.find_element(By.CSS_SELECTOR, '[data-test-id="button-log-in-once"]')
            driver.execute_script("arguments[0].click();", once_btn)
            print("➡ Zalogowano jednorazowo")
            return True
        except:
            return False


def confirm_trusted_device(driver):
    print("✅ Sprawdzam popup 'Urządzenie dodane do zaufanych'")
    wait = WebDriverWait(driver, 20)

    try:
        ok_btn = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-test-id="button-log-in"]'))
        )
        driver.execute_script("arguments[0].click();", ok_btn)
        print("🎉 Kliknięto OK (zaufane urządzenie)")
        return True
    except Exception as e:
        print("ℹ️ Brak popup OK:", e)
        return False

# ===== MAIN =====
def main():
    print("🚀 Orange Selenium Bot Start")

    if not LOGIN or not PASSWORD or not TOKEN or not CHAT_ID:
        raise Exception("❌ ENV variables missing")

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--user-data-dir=/data/chrome")

    # fixed UA (VERY IMPORTANT)
    options.add_argument("--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

    # anti automation flags
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 40)

    # OPEN LOGIN PAGE
    driver.get("https://www.orange.pl/zaloguj")
    accept_cookies(driver)

    # LOGIN
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="input-login"]'))).send_keys(LOGIN)
    driver.find_element(By.CSS_SELECTOR, '[data-test-id="button-submit"]').click()

    # PASSWORD
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="input-password"]'))).send_keys(PASSWORD + Keys.ENTER)

    # WAIT FOR SMS PAGE
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="input-otp"]')))
        print("📱 Orange requests SMS")
    except:
        print("✅ Already logged in (no SMS)")
        driver.save_screenshot(SCREENSHOT)
        tg_send("✅ Orange login OK (bez SMS)")
        tg_photo(SCREENSHOT)
        driver.quit()
        return

    # ASK TELEGRAM
    tg_send("📱 Podaj kod SMS z Orange (6 cyfr)")

    sms_code = wait_sms()
    if not sms_code:
        tg_send("❌ SMS timeout")
        driver.quit()
        return

    # ENTER SMS
    enter_sms_code(driver, sms_code)
    time.sleep(3)

    # TRUST DEVICE
    trust_device(driver)
    time.sleep(3)

    confirm_trusted_device(driver)
    time.sleep(3)

    # FINAL SCREENSHOT
    driver.save_screenshot(SCREENSHOT)
    tg_send("✅ Orange login SUCCESS")
    tg_photo(SCREENSHOT, "📸 Orange panel")

    driver.quit()
    print("🏁 DONE")


if __name__ == "__main__":
    main()
