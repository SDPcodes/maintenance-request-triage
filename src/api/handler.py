"""POST /requests: classify a tenant's request, draft a work order, and never lose the request."""
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from redact import redact, strip_placeholders
from services import DependencyError, Services
from workorder import SYSTEM_PROMPT, InvalidOutput, parse, user_prompt

MAX_MESSAGE = 2_000
MIN_SCORE = float(os.environ.get("MIN_SCORE", "0.50"))
RETENTION_SECONDS = 30 * 24 * 3600
# A fixed rule, so an urgent hazard does not depend on either model.
HAZARD = re.compile(r"\b(?:spark\w*|smok(?:e|ing)|burning|fire|flames?|shock\w*|live wires?|exposed wires?|gas (?:leak|smell)|"
                    r"smell\w* (?:of )?gas|electrocut\w*)\b", re.I)
_services = None


class BadRequest(ValueError):
    pass


def log(event, **fields):
    """Log decisions only, never request text or contact details."""
    print(json.dumps({"event": event, **fields}))


def read_request(event):
    try:
        body = json.loads(event.get("body") or "")
    except (ValueError, RecursionError) as error:
        raise BadRequest("body must be JSON") from error
    if not isinstance(body, dict):
        raise BadRequest("body must be a JSON object")
    message = body.get("message")
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE:
        raise BadRequest(f"message must be text of 1 to {MAX_MESSAGE} characters")
    contact = {}
    for field in ("name", "phone", "email", "unit"):
        value = body.get(field, "")
        if not isinstance(value, str) or len(value) > 120:
            raise BadRequest(f"{field} must be text of at most 120 characters")
        if value.strip():
            contact[field] = value.strip()
    return message.strip(), contact


def draft(services, text, category, time_left):
    """Return (work order or None, status). Any doubt means no model text is used."""
    try:
        masked, blocked, _ = services.guard(text, "INPUT")
        if blocked:
            return None, "INPUT_BLOCKED"
        prompt = user_prompt(masked, category)
        for attempt in (1, 2):
            try:
                order = parse(services.generate(SYSTEM_PROMPT, prompt))
                break
            except InvalidOutput as error:
                log("invalid_model_output", attempt=attempt, reason=str(error))
                if attempt == 2 or time_left() < 11_000:
                    return None, "OUTPUT_INVALID"
        # Any intervention on the output, including masking, rejects it.
        _, _, changed = services.guard(f"{order['title']}. {order['summary']}", "OUTPUT")
        return (None, "OUTPUT_BLOCKED") if changed else (order, "GENERATED")
    except DependencyError as error:
        log("dependency_failed", dependency=str(error))
        return None, "FOUNDATION_MODEL_UNAVAILABLE"


def triage(services, message, contact, time_left):
    text, removed = redact(message, contact.values())
    request_id = f"req-{uuid.uuid4()}"
    record = {"requestId": request_id, "status": "RECEIVED", "receivedAt": datetime.now(timezone.utc).isoformat(),
              "expiresAt": int(time.time()) + RETENTION_SECONDS, "message": text, "contact": contact}
    services.save(record)  # saved before any model is called, so a later failure cannot lose it

    reasons = []
    prediction = None
    try:
        prediction = services.classify(strip_placeholders(text) or "unspecified")
        if prediction["score"] < MIN_SCORE:
            reasons.append("LOW_CONFIDENCE")
    except DependencyError as error:
        log("dependency_failed", dependency=str(error))
        reasons.append("CLASSIFIER_UNAVAILABLE")
    team = prediction["category"] if prediction and not reasons else None

    hazard = bool(HAZARD.search(message))
    if hazard:
        reasons.append("HAZARD_REPORTED")
    order, order_status = draft(services, text, team, time_left)
    if order is None:
        reasons.append(order_status)
    result = {
        "requestId": request_id,
        "team": team or "coordinator",
        "priority": "high" if hazard else order["priority"] if order else "medium",
        "needsCoordinator": bool(reasons),
        "reasons": reasons,
        "prediction": prediction,
        "workOrder": {"title": order["title"], "summary": order["summary"]} if order else None,
        "workOrderStatus": order_status,
        "personalDetailsRemoved": removed,
    }
    stored = True
    try:
        services.save(json.loads(json.dumps({**record, "status": "TRIAGED", "result": result}), parse_float=Decimal))
    except DependencyError:
        stored = False
        log("result_not_saved", requestId=request_id)
    log("triaged", requestId=request_id, team=result["team"], reasons=reasons, workOrderStatus=order_status,
        modelVersion=prediction["modelVersion"] if prediction else None, removed=removed, resultSaved=stored)
    return result


def respond(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def handler(event, context):
    global _services
    try:
        message, contact = read_request(event)
    except BadRequest as error:
        return respond(400, {"error": str(error)})
    try:
        _services = _services or Services()
        return respond(200, triage(_services, message, contact, context.get_remaining_time_in_millis))
    except DependencyError:
        log("request_not_saved")
        return respond(503, {"error": "The request was not saved. Please try again."})
