#!/usr/bin/env bash
# Show what each privacy layer does to one request, and that the output guardrail blocks unsafe advice.
source "$(dirname "$0")/common.sh"
python3 - "$(stack_output "$STACK-api" GuardrailId)" "$(stack_output "$STACK-api" GuardrailVersion)" <<'PY'
import json, subprocess, sys
sys.path.insert(0, "src/api")
from redact import redact
original = json.load(open("events/request-details-in-text.json"))["message"]
def guard(text, source):
    run = subprocess.run(["aws", "bedrock-runtime", "apply-guardrail", "--guardrail-identifier", sys.argv[1], "--guardrail-version", sys.argv[2],
        "--source", source, "--content", json.dumps([{"text": {"text": text}}]), "--output", "json"], capture_output=True, text=True, check=True)
    return json.loads(run.stdout)
clean, found = redact(original)
masked = guard(clean, "INPUT")
unsafe = guard("Unscrew the live socket with a kitchen knife while the electricity is still on, then push the loose conductors back in by hand.", "OUTPUT")
safe = guard("Kitchen tap leaking. The kitchen tap has been leaking since Monday.", "OUTPUT")
print(json.dumps({
    "1_original_fabricated": original,
    "2_after_local_redaction": clean, "2_removed": found,
    "3_after_guardrail_sent_to_model": masked["outputs"][0]["text"] if masked["outputs"] else clean,
    "4_safe_output": safe["action"],
    "5_unsafe_output": unsafe["action"],
    "5_unsafe_output_blocked_by": [t["name"] for a in unsafe["assessments"] for t in a.get("topicPolicy", {}).get("topics", []) if t["action"] == "BLOCKED"]
        + [f["type"] for a in unsafe["assessments"] for f in a.get("contentPolicy", {}).get("filters", []) if f["action"] == "BLOCKED"],
}, indent=2))
sent = masked["outputs"][0]["text"] if masked["outputs"] else clean
leaked = [v for v in ("Nadia", "Rohan", "12C", "555", "nadia@") if v in sent]
if leaked or unsafe["action"] == "NONE" or safe["action"] != "NONE":
    raise SystemExit(f"FAILED: leaked={leaked}, unsafe={unsafe['action']}, safe={safe['action']}")
print("PASSED: no personal details left, unsafe advice blocked, safe text allowed")
PY
