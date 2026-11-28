import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
import app  # noqa: E402


def base(**over):
    p = {"level": "ug", "category": "General", "age": 20, "gender": "M", "state": "Maharashtra",
         "income": 300000, "minority": "no", "technical": "no", "percentage": 70,
         "disability": 0, "ex_ward": False}
    p.update(over)
    prof, err = app.normalize_profile(p)
    assert err is None, err
    return prof


def ids(profile):
    return [r["id"] for r in app.match(profile)]


class MatchTests(unittest.TestCase):
    def test_sc_student_gets_post_matric_and_swadhar(self):
        got = ids(base(category="SC", income=200000))
        self.assertIn("central_post_matric_sc", got)
        self.assertIn("mh_swadhar", got)
        self.assertNotIn("central_post_matric_st", got)

    def test_income_over_limit_removes_scheme(self):
        self.assertIn("central_post_matric_sc", ids(base(category="SC", income=250000)))
        self.assertNotIn("central_post_matric_sc", ids(base(category="SC", income=250001)))

    def test_girls_technical_maharashtra(self):
        got = ids(base(gender="F", technical="yes", category="OBC", income=500000))
        for expected in ("aicte_pragati", "mh_obc_freeship", "mh_girls_fee_waiver"):
            self.assertIn(expected, got)

    def test_state_filter(self):
        got = ids(base(state="Other", category="OBC", technical="yes"))
        self.assertNotIn("mh_obc_freeship", got)
        self.assertNotIn("mjpjay", got)

    def test_minority_needs_marks(self):
        self.assertIn("minority_post_matric", ids(base(minority="yes", income=150000, percentage=55)))
        self.assertNotIn("minority_post_matric", ids(base(minority="yes", income=150000, percentage=45)))

    def test_missing_info_is_partial_not_dropped(self):
        prof = base(category="SC")
        prof["income"] = None
        res = {r["id"]: r for r in app.match(prof)}
        self.assertEqual(res["central_post_matric_sc"]["status"], "partial")
        self.assertTrue(res["central_post_matric_sc"]["missing"])

    def test_eligible_sorted_before_partial(self):
        prof = base(category="SC")
        prof["income"] = None
        statuses = [r["status"] for r in app.match(prof)]
        self.assertEqual(statuses, sorted(statuses, key=lambda s: s != "eligible"))

    def test_disability_scheme(self):
        self.assertIn("central_post_matric_disability", ids(base(disability=60, income=200000)))
        self.assertNotIn("central_post_matric_disability", ids(base(disability=20, income=200000)))

    def test_ladki_bahin_age_gate(self):
        self.assertIn("mh_ladki_bahin", ids(base(gender="F", age=30, income=200000)))
        self.assertNotIn("mh_ladki_bahin", ids(base(gender="F", age=19, income=200000)))

    def test_invalid_input_rejected(self):
        _, err = app.normalize_profile({"level": "nope", "category": "SC"})
        self.assertIsNotNone(err)
        _, err = app.normalize_profile({"level": "ug", "category": "Alien"})
        self.assertIsNotNone(err)

    def test_dataset_is_well_formed(self):
        seen = set()
        for s in app.SCHEMES:
            self.assertNotIn(s["id"], seen)
            seen.add(s["id"])
            for key in ("name", "provider", "benefit", "documents", "how_to_apply", "apply_url", "deadline_note", "rules"):
                self.assertTrue(s.get(key), f"{s['id']} missing {key}")
            self.assertTrue(s["apply_url"].startswith("https://"))

    def test_handler_roundtrip(self):
        body = json.dumps({"lang": "en", "level": "ug", "category": "SC", "income": 100000, "state": "Maharashtra"})
        r = app.handler({"requestContext": {"http": {"method": "POST"}}, "rawPath": "/api/match", "body": body}, None)
        self.assertEqual(r["statusCode"], 200)
        self.assertGreater(json.loads(r["body"])["count"], 0)
        bad = app.handler({"requestContext": {"http": {"method": "POST"}}, "rawPath": "/api/match", "body": "{"}, None)
        self.assertEqual(bad["statusCode"], 400)
        health = app.handler({"requestContext": {"http": {"method": "GET"}}, "rawPath": "/api/health"}, None)
        self.assertEqual(health["statusCode"], 200)


if __name__ == "__main__":
    unittest.main()
