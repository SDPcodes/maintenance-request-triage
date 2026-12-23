"""Model and release-gate tests. Run inside the project image."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/model"), str(ROOT / "pipeline")]

import serve  # noqa: E402
from dataset import load  # noqa: E402
from definition import CRITERIA, build  # noqa: E402
from evaluate import score  # noqa: E402
from local_gate import decide  # noqa: E402
from train import fit  # noqa: E402


def evaluated(training_file):
    model = fit(*load(ROOT / "data" / training_file))
    return model, score(model, "test", *load(ROOT / "data/test.csv"))


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good, cls.good_report = evaluated("train.csv")
        cls.bad, cls.bad_report = evaluated("train_mislabelled.csv")

    def test_good_model_is_registered(self):
        self.assertEqual(decide(self.good_report)["nextStep"], "RegisterCandidate")

    def test_mislabelled_model_is_rejected(self):
        result = decide(self.bad_report)
        self.assertEqual(result["nextStep"], "RejectModel")
        self.assertFalse(result["checks"][0]["passed"])

    def test_each_criterion_can_reject_alone(self):
        for metric, minimum in CRITERIA.items():
            report = {"metrics": {name: {"value": 1.0} for name in CRITERIA}}
            self.assertEqual(decide(report)["nextStep"], "RegisterCandidate")
            report["metrics"][metric]["value"] = minimum
            self.assertEqual(decide(report)["nextStep"], "RegisterCandidate")
            report["metrics"][metric]["value"] = minimum - 0.001
            self.assertEqual(decide(report)["nextStep"], "RejectModel")

    def test_registration_needs_manual_approval(self):
        register = build("b", "r", "g")["Steps"][-1]["Arguments"]["IfSteps"][0]
        self.assertEqual(register["Arguments"]["ModelApprovalStatus"], "PendingManualApproval")

    def test_train_and_test_do_not_overlap(self):
        self.assertFalse(set(load(ROOT / "data/train.csv")[0]) & set(load(ROOT / "data/test.csv")[0]))

    def test_serving_contract(self):
        result = serve.classify(self.good, "v", {"text": "the socket is sparking"})
        self.assertEqual((result["category"], result["modelVersion"]), ("electrical", "v"))
        for payload in ({}, [], {"text": ""}, {"text": 1}, {"text": "x" * 2001}):
            with self.assertRaises(ValueError):
                serve.classify(self.good, "v", payload)


if __name__ == "__main__":
    unittest.main()
