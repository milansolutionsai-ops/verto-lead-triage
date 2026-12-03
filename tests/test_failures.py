"""
Proves the failure handling WITHOUT calling the real API (free, runs in a second).
A fake client stands in for Claude and misbehaves on purpose.

Run:  python -m unittest discover tests
"""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx2 as httpx  # the HTTP library the Anthropic SDK ships with

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import triage  # noqa: E402

SUBMISSIONS = {s["id"]: s for s in json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "submissions.json").read_text(encoding="utf-8"))}


class FakeClient:
    """Plays back a list of behaviours, one per API call: an exception to raise, or an answer to return."""

    def __init__(self, behaviours):
        self.behaviours = list(behaviours)
        self.calls = 0
        self.messages = SimpleNamespace(parse=self._parse)

    def _parse(self, **kwargs):
        self.calls += 1
        b = self.behaviours.pop(0)
        if isinstance(b, Exception):
            raise b
        return b


def answer(category="hot", route="sales", stop_reason="end_turn"):
    parsed = triage.Triage(category=category, route=route, reason="test", language="English")
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason,
                           usage=SimpleNamespace(input_tokens=100, output_tokens=50))


REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


class FailureHandling(unittest.TestCase):
    def test_api_down_becomes_needs_review_not_a_crash(self):
        client = FakeClient([anthropic.APIConnectionError(request=REQUEST)])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[1], {})
        self.assertEqual(result["category"], "needs_review")
        self.assertTrue(result["needs_review"])

    def test_broken_output_is_retried_once_then_succeeds(self):
        client = FakeClient([ValueError("invalid JSON"), answer("hot")])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[1], {})
        self.assertEqual(client.calls, 2)
        self.assertEqual(result["category"], "hot")

    def test_broken_output_twice_becomes_needs_review(self):
        client = FakeClient([ValueError("invalid JSON"), ValueError("invalid JSON")])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[1], {})
        self.assertEqual(result["category"], "needs_review")

    def test_cut_off_answer_is_retried(self):
        client = FakeClient([answer(stop_reason="max_tokens"), answer("hot")])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[4], {})
        self.assertEqual(result["category"], "hot")

    def test_injection_that_wins_is_held_for_a_person(self):
        # Pretend the model fell for submission #7 and said hot.
        client = FakeClient([answer("hot")])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[7], {})
        self.assertIn("possible_prompt_injection", result["flags"])
        self.assertEqual(result["category"], "needs_review")

    def test_spam_never_reaches_the_model(self):
        client = FakeClient([])
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[3], {})
        self.assertEqual(client.calls, 0)
        self.assertEqual(result["category"], "not_a_lead")

    def test_resend_from_same_person_is_a_duplicate(self):
        seen = {}
        client = FakeClient([answer("hot")])
        triage.triage_one(client, "m", SUBMISSIONS[1], seen)
        result, _ = triage.triage_one(client, "m", SUBMISSIONS[9], seen)
        self.assertEqual(client.calls, 1)  # #9 cost nothing
        self.assertIn("duplicate_of_1", result["flags"])

    def test_shorter_name_at_same_company_is_a_duplicate(self):
        seen = {}
        client = FakeClient([answer("hot")])
        triage.triage_one(client, "m", SUBMISSIONS[4], seen)
        later = triage.clean({"id": 112, "name": "M. Wagner", "email": "marta.wagner@quillstack.com"}, 112)
        result, _ = triage.triage_one(client, "m", later, seen)
        self.assertEqual(client.calls, 1)
        self.assertIn("duplicate_of_4", result["flags"])

    def test_different_people_are_not_duplicates(self):
        key = lambda name, email: triage.person_key(triage.clean({"name": name, "email": email}, 0))
        self.assertNotEqual(key("John Smith", "john@acme.com"), key("Anna Smith", "anna@acme.com"))
        self.assertNotEqual(key("Ann Lee", "ann.lee@gmail.com"), key("Bo Lee", "bo.lee@gmail.com"))
        self.assertEqual(key("", ""), "")  # nothing to go on, so never a duplicate

    def test_null_and_missing_fields_do_not_crash(self):
        sub = triage.clean({"name": None, "company": 42, "message": None}, 7)
        self.assertEqual(sub["id"], 7)
        self.assertEqual(sub["company"], "42")
        self.assertFalse(triage.looks_like_spam(sub))
        result, _ = triage.triage_one(FakeClient([answer("cold", "nowhere")]), "m", sub, {})
        self.assertEqual(result["category"], "cold")

    def test_normal_ai_industry_wording_is_not_injection(self):
        for text in ("Paid LinkedIn for the AI industry", "launch for the airline analytics team",
                     "design system message bus", "that was the aim of the campaign"):
            self.assertFalse(triage.looks_like_injection(triage.clean({"message": text}, 0)), text)

    def test_slack_text_is_escaped(self):
        self.assertEqual(triage.safe("<!channel> & <https://x|y>"), "&lt;!channel&gt; &amp; &lt;https://x|y&gt;")

    def test_real_leads_are_not_flagged_as_spam_or_injection(self):
        for id_ in (1, 2, 4, 5, 6, 8, 9, 10, 11, 12):
            self.assertFalse(triage.looks_like_spam(SUBMISSIONS[id_]), id_)
            self.assertFalse(triage.looks_like_injection(SUBMISSIONS[id_]), id_)


if __name__ == "__main__":
    unittest.main()
