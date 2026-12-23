"""First privacy layer: remove personal details before any model sees the text.

The Bedrock guardrail is the second layer and catches names or addresses these patterns miss.
"""
import re

PATTERNS = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){15}\d\b")),
    ("NATIONAL_ID", re.compile(r"\b(?:\d{9}[VvXx]|\d{12})\b")),
    ("PHONE", re.compile(r"(?<![\w.])\+?\(?\d(?:[\s().-]*\d){6,13}\b")),
    ("UNIT", re.compile(r"\b(?:unit|apartment|apt|flat|room)\.?\s*(?:no\.?|number|#)?\s*(?=[\w/-]*\d)[\w/-]+", re.I)),
    ("NAME", re.compile(
        r"(?:(?i:\b(?:my name is|this is|i am|i'm|ask for|call me|contact|regards,?|sincerely,?))\s+)"
        r"((?!(?:I|A|The|My|Our|Urgent|URGENT)\b)[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+){0,2})")),
]


def redact(text, known_values=()):
    """Return (clean_text, sorted list of the kinds of personal detail removed)."""
    found = set()
    for value in sorted({v.strip() for v in known_values if v and len(v.strip()) >= 2}, key=len, reverse=True):
        # Also match each part of a known name, such as the first name alone.
        for part in [value, *(p for p in value.split() if len(p) >= 3)]:
            text, count = re.subn(rf"(?<!\w){re.escape(part)}(?!\w)", "[TENANT_DETAIL]", text, flags=re.I)
            if count:
                found.add("TENANT_DETAIL")
    for kind, pattern in PATTERNS:
        def replace(match, kind=kind):
            found.add(kind)
            if match.groups():
                return match.group(0)[: match.start(1) - match.start(0)] + f"[{kind}]"
            return f"[{kind}]"
        text = pattern.sub(replace, text)
    return text, sorted(found)


def strip_placeholders(text):
    """Drop placeholders for the classifier, which never saw them in training."""
    return re.sub(r"\s+", " ", re.sub(r"\[[A-Z_]+\]|\{[A-Z_]+\}", " ", text)).strip()
