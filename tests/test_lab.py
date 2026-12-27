"""Lab tests that need neither Keycloak nor the applications: python -m unittest discover -s tests -p test_lab.py"""
import pathlib
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lab"))
from config import SEED  # noqa: E402  (config also adds src/ to the path)
from apps import create_app, rights  # noqa: E402
from export_logs import idp_table, lab_time  # noqa: E402
from replay import make_plan  # noqa: E402
from synth import generate, pseudo  # noqa: E402

CLOCK = {"origin": 1000.0, "first": "2026-12-07T08:00:00", "speed": 1440}


class LabTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(list(lab_time([1000.0, 1060.0], CLOCK)),
                         [pd.Timestamp("2026-12-07 08:00"), pd.Timestamp("2026-12-08 08:00")])

    def test_rights_come_from_the_token(self):
        role, department, allowed = rights({"roles": ["default-roles-atlas", "auditor"],
                                            "groups": ["/departments/audit", "/clients/c03"]})
        self.assertEqual((role, department), ("auditor", "audit"))
        self.assertIn(("app_docs", "/clients/c03/reports/1"), allowed)
        self.assertNotIn(("app_docs", "/clients/c04/reports/1"), allowed)
        self.assertNotIn(("app_hr", "/hr/salaries"), allowed)
        self.assertEqual(rights({"roles": [], "groups": []})[2], [])

    def test_pages_need_a_login(self):
        browser = create_app("app_hr").test_client()
        answer = browser.get("/hr/salaries")
        self.assertEqual((answer.status_code, answer.location), (302, "/login?next=/hr/salaries"))
        self.assertEqual(browser.get("/unknown").status_code, 404)

    def test_events_become_the_phase_1_table(self):
        event = {"time": 1000_000, "clientId": "app_hr"}
        table = idp_table([
            {**event, "type": "LOGIN_ERROR", "error": "invalid_user_credentials", "details": {"username": "u001"}},
            {**event, "time": 1001_000, "type": "LOGIN", "sessionId": "s", "details": {"username": "u001"}},
            {**event, "time": 1002_000, "type": "LOGOUT", "sessionId": "s"}], CLOCK, pd.Series({pseudo("s"): 1}))
        self.assertEqual(list(table.type), ["LOGIN_ERROR", "LOGIN", "LOGOUT"])
        self.assertEqual(list(table.session_key), ["", pseudo("s"), pseudo("s")])
        self.assertEqual(set(table.user), {pseudo("u001")})

    def test_plan_keeps_every_step_of_the_generator(self):
        sessions, changes, _ = make_plan(SEED, 20)
        idp, app, labels, _ = generate(SEED, 20)
        self.assertEqual(len(sessions), len(labels))
        self.assertEqual(sum(len(s["steps"]) for s in sessions), len(idp) + len(app))
        self.assertEqual(len(changes), 24)


if __name__ == "__main__":
    unittest.main()
