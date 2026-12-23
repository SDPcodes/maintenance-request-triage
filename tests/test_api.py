"""API tests with fake services: no AWS calls."""
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/api"))
try:
    import boto3  # noqa: F401
except ImportError:  # the fakes never use boto3, so a stand-in is enough to import services.py
    boto3 = types.ModuleType("boto3")
    config, exceptions = types.ModuleType("botocore.config"), types.ModuleType("botocore.exceptions")
    config.Config = dict
    exceptions.BotoCoreError = type("BotoCoreError", (Exception,), {})
    exceptions.ClientError = type("ClientError", (Exception,), {})
    sys.modules.update({"boto3": boto3, "botocore": types.ModuleType("botocore"),
                        "botocore.config": config, "botocore.exceptions": exceptions})

import handler  # noqa: E402
from redact import redact  # noqa: E402
from services import DependencyError  # noqa: E402
from workorder import InvalidOutput, parse  # noqa: E402

GOOD = {"title": "Leaking kitchen tap", "summary": "Kitchen tap has leaked since Monday.", "priority": "medium"}


class Fake:
    def __init__(self, category="plumbing", score=0.9, replies=None, guard=None, down=()):
        self.category, self.score, self.down = category, score, down
        self.replies = list(replies or [json.dumps(GOOD)])
        self.guard_results = guard or {}
        self.saved, self.sent = [], []

    def check(self, name):
        if name in self.down:
            raise DependencyError(name)

    def save(self, item):
        self.check("storage")
        self.saved.append(item)

    def classify(self, text):
        self.sent.append(text)
        self.check("classifier")
        return {"category": self.category, "score": self.score, "modelVersion": "test"}

    def guard(self, text, source):
        self.sent.append(text)
        self.check("guardrail")
        return self.guard_results.get(source, (text, False, False))

    def generate(self, system, prompt):
        self.sent.append(prompt)
        self.check("foundation model")
        return self.replies.pop(0)


def call(fake, body, time_left=29_000):
    handler._services = fake
    context = types.SimpleNamespace(get_remaining_time_in_millis=lambda: time_left)
    response = handler.handler({"body": body if isinstance(body, str) else json.dumps(body)}, context)
    return response["statusCode"], json.loads(response["body"])


class RedactionTests(unittest.TestCase):
    def test_personal_details_are_removed(self):
        text = ("My name is Nadia Example, apartment 12C, +94 77 555 0100, nadia@example.com, "
                "NIC 901234567V, card 4111 1111 1111 1111.")
        clean, found = redact(text)
        for secret in ("Nadia", "Example", "12C", "555", "nadia@", "901234567V", "4111"):
            self.assertNotIn(secret, clean)
        self.assertEqual(found, ["CARD", "EMAIL", "NAME", "NATIONAL_ID", "PHONE", "UNIT"])

    def test_known_contact_values_are_removed_anywhere(self):
        self.assertNotIn("nadia", redact("nadia here, tap is broken", ["Nadia Example"])[0].lower())

    def test_ordinary_requests_are_unchanged(self):
        for text in ("The flat screen bracket is loose", "I am home after 5pm", "The room is cold", "Tap leaks since 2 days"):
            self.assertEqual(redact(text), (text, []))


class OutputValidationTests(unittest.TestCase):
    def test_valid_and_fenced_json(self):
        self.assertEqual(parse(json.dumps(GOOD)), GOOD)
        self.assertEqual(parse(f"```json\n{json.dumps(GOOD)}\n```"), GOOD)

    def test_bad_replies_are_rejected(self):
        bad = ["not json", "[]", json.dumps({**GOOD, "extra": 1}), json.dumps({"title": "x"}),
               json.dumps({**GOOD, "priority": "critical"}), json.dumps({**GOOD, "summary": ""}),
               json.dumps({**GOOD, "summary": "x" * 501}), json.dumps({**GOOD, "title": 5}),
               json.dumps({**GOOD, "summary": "Call +94 77 555 0100"}), json.dumps({**GOOD, "summary": "Visit http://bad.example"}),
               json.dumps({**GOOD, "summary": "The tenant should open the socket and fix it"}),
               json.dumps({**GOOD, "summary": "Bypass the breaker"}), json.dumps({**GOOD, "summary": "Contact [NAME]"})]
        for reply in bad:
            with self.subTest(reply=reply[:60]), self.assertRaises(InvalidOutput):
                parse(reply)


class TriageTests(unittest.TestCase):
    message = {"message": "The kitchen tap leaks", "name": "Nadia Example"}

    def test_success(self):
        fake = Fake()
        status, body = call(fake, self.message)
        self.assertEqual((status, body["team"], body["needsCoordinator"]), (200, "plumbing", False))
        self.assertEqual(body["workOrder"]["title"], GOOD["title"])
        self.assertEqual([item["status"] for item in fake.saved], ["RECEIVED", "TRIAGED"])

    def test_no_personal_details_reach_any_model(self):
        fake = Fake()
        event = json.loads((ROOT / "events/request-personal-details.json").read_text())
        call(fake, event)
        sent = " ".join(fake.sent)
        for value in ("Nadia", "12C", "555 0100", "nadia@example.com"):
            self.assertNotIn(value, sent)

    def test_guardrail_masked_text_is_what_the_model_receives(self):
        fake = Fake(guard={"INPUT": ("tap leaks for {NAME}", False, True)})
        call(fake, self.message)
        self.assertIn("tap leaks for {NAME}", fake.sent[-2])

    def test_low_confidence_goes_to_coordinator(self):
        _, body = call(Fake(score=0.3), self.message)
        self.assertEqual((body["team"], body["reasons"]), ("coordinator", ["LOW_CONFIDENCE"]))

    def test_hazard_is_high_priority_even_when_everything_is_down(self):
        _, body = call(Fake(down=("classifier", "guardrail")), {"message": "The socket is sparking"})
        self.assertEqual((body["team"], body["priority"], body["needsCoordinator"]), ("coordinator", "high", True))
        self.assertIn("HAZARD_REPORTED", body["reasons"])

    def test_foundation_model_down_keeps_routing(self):
        for name in ("guardrail", "foundation model"):
            with self.subTest(name):
                fake = Fake(down=(name,))
                status, body = call(fake, self.message)
                self.assertEqual((status, body["team"], body["workOrder"]), (200, "plumbing", None))
                self.assertEqual(body["workOrderStatus"], "FOUNDATION_MODEL_UNAVAILABLE")
                self.assertEqual(fake.saved[-1]["status"], "TRIAGED")

    def test_classifier_down_still_drafts(self):
        _, body = call(Fake(down=("classifier",)), self.message)
        self.assertEqual((body["team"], body["reasons"]), ("coordinator", ["CLASSIFIER_UNAVAILABLE"]))
        self.assertIsNotNone(body["workOrder"])

    def test_invalid_output_is_retried_once(self):
        self.assertEqual(call(Fake(replies=["oops", json.dumps(GOOD)]), self.message)[1]["workOrderStatus"], "GENERATED")
        self.assertEqual(call(Fake(replies=["oops", "oops"]), self.message)[1]["workOrderStatus"], "OUTPUT_INVALID")
        self.assertEqual(call(Fake(replies=["oops"]), self.message, 5_000)[1]["workOrderStatus"], "OUTPUT_INVALID")

    def test_guardrail_blocks(self):
        for source, expected in (("INPUT", "INPUT_BLOCKED"), ("OUTPUT", "OUTPUT_BLOCKED")):
            with self.subTest(source):
                _, body = call(Fake(guard={source: ("", True, True)}), self.message)
                self.assertEqual((body["workOrder"], body["workOrderStatus"]), (None, expected))

    def test_storage_down_asks_the_caller_to_retry(self):
        fake = Fake(down=("storage",))
        self.assertEqual(call(fake, self.message)[0], 503)
        self.assertEqual(fake.sent, [])

    def test_bad_requests(self):
        for body in ("", "not json", "[]", {"message": ""}, {"message": 5}, {"message": "x" * 2001}, {"message": "ok", "name": 1}):
            with self.subTest(str(body)[:30]):
                self.assertEqual(call(Fake(), body)[0], 400)


if __name__ == "__main__":
    unittest.main()
