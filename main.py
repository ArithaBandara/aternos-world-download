import json
import time
import urllib.request
from getpass import getpass
import sys
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.firefox.service import Service

HEADLESS = True
BASE_DIR = Path(__file__).resolve().parent
FIREFOX_BIN = BASE_DIR / "firefox" / "firefox"
UBLOCK_XPI = BASE_DIR / "ublock_origin.firefox.signed.xpi"
UBLOCK_API = "https://api.github.com/repos/gorhill/uBlock/releases/latest"
DOWNLOAD_DIR = BASE_DIR / "downloads"

BASE_URL = "https://aternos.org"

OVERLAY = (By.CSS_SELECTOR, 'div[style*="10601"]')
CONTINUE_BTN = (By.CSS_SELECTOR, "div.btn-white")
DOWNLOAD_BTN = (By.CSS_SELECTOR, "button.js-download-world")
CAPTCHA = (By.CSS_SELECTOR, 'iframe[src*="hcaptcha"]')

current_step = "start"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def step(msg):
    global current_step
    current_step = msg
    log(msg)


USERNAME = input("Username: ").strip()
PASSWORD = input("Password: ").strip()
SERVER_NAME = input("SERVER_NAME: ").strip()


def ensure_ublock():
    if UBLOCK_XPI.exists():
        log("uBlock already downloaded")
        return
    step("downloading latest stable uBlock Origin")
    req = urllib.request.Request(UBLOCK_API, headers={"User-Agent": "selenium-script"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        release = json.load(resp)
    url = next(
        a["browser_download_url"]
        for a in release["assets"]
        if a["name"].endswith(".firefox.signed.xpi")
    )
    urllib.request.urlretrieve(url, UBLOCK_XPI)
    log(f"uBlock {release['tag_name']} saved")


ensure_ublock()
DOWNLOAD_DIR.mkdir(exist_ok=True)

step("starting Firefox")

options = Options()
service = Service(service_args=["--allow-system-access"])


if HEADLESS:
    options.add_argument("--headless")
if FIREFOX_BIN.exists():
    options.binary_location = str(FIREFOX_BIN)
options.set_preference("browser.download.folderList", 2)
options.set_preference("browser.download.dir", str(DOWNLOAD_DIR))
options.set_preference("browser.download.useDownloadDir", True)
options.set_preference(
    "browser.helperApps.neverAsk.saveToDisk",
    "application/zip,application/x-zip-compressed,application/octet-stream",
)

driver = webdriver.Firefox(
    options=options,
    service=service
    )


wait = WebDriverWait(driver, 15)
log("Firefox started")

step("installing uBlock")
driver.install_web_extension(str(UBLOCK_XPI), permanent=True)
log("uBlock installed")


def safe_click(locator):
    try:
        wait.until(EC.element_to_be_clickable(locator)).click()
    except (ElementClickInterceptedException, TimeoutException):
        log("normal click failed, using JS click")
        el = wait.until(EC.presence_of_element_located(locator))
        driver.execute_script("arguments[0].click();", el)


def select_server(name):
    el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f'a[title="{name}"]')))
    log(f"server '{name}' found")
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    driver.execute_script("arguments[0].click();", el)


def pass_ad_wall(timeout=10):
    try:
        WebDriverWait(driver, timeout).until(EC.visibility_of_element_located(OVERLAY))
    except TimeoutException:
        log("no ad wall appeared")
        return
    log("ad wall appeared")
    safe_click(CONTINUE_BTN)
    log("Continue clicked")
    WebDriverWait(driver, timeout).until(EC.invisibility_of_element_located(OVERLAY))
    log("ad wall gone")


def login():
    step(f"opening {BASE_URL}/go/")
    driver.get(f"{BASE_URL}/go/")
    log("/go page loaded")

    step("waiting for login form")
    form = wait.until(EC.visibility_of_element_located(
        (By.CSS_SELECTOR, ".go-wrapper .go .login .login-form")))
    log("login form found")

    step("typing username and password")
    form.find_element(By.CSS_SELECTOR, ".username").send_keys(USERNAME)
    form.find_element(By.CSS_SELECTOR, ".password").send_keys(PASSWORD)
    log("credentials typed")

    step("clicking login")
    form.find_element(By.CLASS_NAME, "login-button").click()

    step("waiting for login to finish")
    try:
        WebDriverWait(driver, 60).until(EC.url_to_be(f"{BASE_URL}/servers/"))
    except TimeoutException:
        if driver.find_elements(*CAPTCHA):
            log("hCaptcha detected, use a different IP or wait before retrying")
        else:
            log(f"login did not finish, current url: {driver.current_url}")
        raise
    log("login done, on /servers/")


PROGRESS_JS = """
const done = arguments[arguments.length - 1];
(async () => {
  let Downloads;
  try {
    ({ Downloads } = ChromeUtils.importESModule("resource://gre/modules/Downloads.sys.mjs"));
  } catch (e) {
    ({ Downloads } = ChromeUtils.import("resource://gre/modules/Downloads.jsm"));
  }
  const list = await Downloads.getList(Downloads.ALL);
  const items = await list.getAll();
  done(items.map(d => ({
    cur: d.currentBytes,
    total: d.hasProgress ? d.totalBytes : 0,
    ok: d.succeeded,
    err: d.error ? String(d.error) : null,
    path: d.target.path,
  })));
})();
"""


def get_progress():
    try:
        driver.set_context("chrome")
        items = driver.execute_async_script(PROGRESS_JS)
        return items[-1] if items else None
    except Exception:
        return None
    finally:
        try:
            driver.set_context("content")
        except Exception:
            pass


def draw_bar(cur, total, width=50):
    size = f"{cur / 1048576:.2f}M"
    if total > 0:
        filled = int(width * cur / total)
        if filled >= width:
            bar = "=" * width
        elif filled > 0:
            bar = "=" * (filled - 1) + ">"
        else:
            bar = ""
        text = f"{int(cur * 100 / total):3d}%[{bar.ljust(width)}] {size:>9}"
    else:
        text = f"  ?%[{'downloading...'.center(width)}] {size:>9}"
    sys.stdout.write("\r" + text)
    sys.stdout.flush()


def download_world(timeout=3600):
    before = set(DOWNLOAD_DIR.iterdir())
    safe_click(DOWNLOAD_BTN)
    step("download button clicked, waiting for file")
    end = time.time() + timeout
    while time.time() < end:
        p = get_progress()
        if p:
            draw_bar(p["cur"], p["total"])
            if p["err"]:
                print()
                raise RuntimeError(f"download failed: {p['err']}")
            if p["ok"]:
                print()
                return p["path"]
        else:
            new = set(DOWNLOAD_DIR.iterdir()) - before
            if new:
                size = sum(f.stat().st_size for f in new if f.exists())
                draw_bar(size, 0)
                if not any(f.suffix == ".part" for f in new):
                    print()
                    return sorted(new)[0]
        time.sleep(1)
    raise TimeoutException("download did not finish in time")

try:
    login()

    step(f"selecting server '{SERVER_NAME}'")
    select_server(SERVER_NAME)
    log("server clicked")

    step("checking ad wall 1")
    pass_ad_wall()

    step(f"opening {BASE_URL}/worlds/")
    driver.get(f"{BASE_URL}/worlds/")
    log("/worlds page loaded")

    step("checking ad wall 2")
    pass_ad_wall()

    step("starting world download")
    log(f"DONE, saved: {download_world()}")

except Exception as e:
    log(f"FAILED at step: {current_step}")
    log(f"error: {e!r}")
    try:
        shot = BASE_DIR / "error.png"
        driver.save_screenshot(str(shot))
        log(f"screenshot saved: {shot.name}, url: {driver.current_url}")
    except Exception:
        pass

finally:
    driver.quit()