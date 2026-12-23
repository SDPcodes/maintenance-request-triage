"""Apply the pipeline's own gate conditions to an evaluation report, without AWS.

It reads the Condition step from the generated definition, so the local test and
the cloud pipeline cannot drift apart.
"""
import json
import sys
from pathlib import Path

from definition import build


def decide(report):
    gate = next(step for step in build("local", "local", "local")["Steps"] if step["Type"] == "Condition")["Arguments"]
    checks = []
    for condition in gate["Conditions"]:
        if condition["Type"] != "GreaterThanOrEqualTo":
            raise ValueError("unsupported condition type")
        path = condition["LeftValue"]["Std:JsonGet"]["Path"]
        value = report
        for key in path.split("."):
            value = value[key]
        checks.append({"metric": path, "value": round(value, 4), "minimum": condition["RightValue"],
                       "passed": value >= condition["RightValue"]})
    branch = gate["IfSteps"] if all(check["passed"] for check in checks) else gate["ElseSteps"]
    return {"nextStep": branch[0]["Name"], "checks": checks}


if __name__ == "__main__":
    result = decide(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["nextStep"] == "RegisterCandidate" else 1)
