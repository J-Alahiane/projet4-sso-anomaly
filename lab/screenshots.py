"""Real screenshots of the running lab, taken with the installed Edge browser. Password fields show dots only.

uv run --with playwright --python .venv python lab/screenshots.py setup|apps|live|events
"""
import sys

from playwright.sync_api import sync_playwright

from config import APPS, KEYCLOAK, REALM, ROOT, load_secrets, user_password

OUT = ROOT / "docs" / "images" / "phase2"
CONSOLE = f"{KEYCLOAK}/admin/master/console/#/{REALM}"


def main(stage):
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_context(viewport={"width": 1360, "height": 800}).new_page()

        def shot(name):
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1200)
            page.screenshot(path=OUT / f"{name}.png")
            print("saved", name, flush=True)

        def login(username, password):
            page.fill("#username", username)
            page.fill("#password", password)

        def console(path, name):
            page.goto(f"{CONSOLE}/{path}")
            shot(name)

        def open_console(name=None):
            page.goto(f"{CONSOLE}/clients")
            page.wait_for_selector("#username")
            login("admin", load_secrets()["admin"])
            if name:
                shot(name)
            page.click("#kc-login")
            page.wait_for_selector("text=Current realm")

        if stage == "setup":
            open_console("01_admin_login")
            for path, name in (("clients", "02_clients"), ("roles", "03_roles"), ("groups", "04_groups"),
                               ("users", "05_users"), ("realm-settings/events", "06_event_settings")):
                console(path, name)
            page.get_by_role("tab", name="User events settings").click()
            shot("06_event_settings")
        elif stage == "apps":  # u001 is an auditor
            page.goto(APPS["app_hr"])
            page.wait_for_selector("#username")
            login("u001", "wrong-password")
            page.click("#kc-login")
            shot("07_failed_login")
            login("u001", user_password("u001"))
            shot("08_login_form")
            page.click("#kc-login")
            shot("09_app_hr_home")
            page.goto(APPS["app_hr"] + "/me/payslips")
            shot("10_allowed_page")
            page.goto(APPS["app_hr"] + "/hr/salaries")
            shot("11_refused_page")
            page.goto(APPS["app_docs"])  # no password here: single sign-on
            shot("12_sso_app_docs")
            page.goto(APPS["app_docs"] + "/logout")
            shot("13_logged_out")
        elif stage == "live":
            open_console()
            console("sessions", "14_live_sessions")
            console("events/user-events", "15_live_events")
        elif stage == "events":
            open_console()
            console("events/user-events", "16_events_after_run")
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
