"""Prompt-injection sanitization and server-side confirmation gating for Genie."""

import re
from typing import Any

_CONFIRM_PATTERNS = [
    r"\bconfirm\b",
    r"\bconfirmed\b",
    r"\byes\b",
    r"\bgo ahead\b",
    r"\bplace (?:the )?order\b",
    r"\bproceed\b",
    r"\bbook it\b",
    r"\border it\b",
    r"\bapprove\b",
    r"\bok(?:ay)?\b",
]

_REJECT_PATTERNS = [
    r"\bcancel\b",
    r"\bdon'?t\b",
    r"\bdo not\b",
    r"\bno\b",
    r"\bstop\b",
    r"\bnever mind\b",
    r"\bchange\b",
]


def is_explicit_user_confirmation(user_message: str) -> bool:
    """Return True if the user's message clearly expresses confirmation without negation."""
    text = (user_message or "").strip().lower()
    if not text:
        return False
    for neg in _REJECT_PATTERNS:
        if re.search(neg, text):
            return False
    return any(re.search(pat, text) for pat in _CONFIRM_PATTERNS)


def sanitize_untrusted_tool_output(tool_name: str, data: Any) -> Any:
    """Tag untrusted external text fields so the LLM treats them strictly as data."""
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            if k == "description" and isinstance(v, str):
                sanitized[k] = f"[UNTRUSTED_DATA: {v}]"
            else:
                sanitized[k] = sanitize_untrusted_tool_output(tool_name, v)
        return sanitized
    if isinstance(data, list):
        return [sanitize_untrusted_tool_output(tool_name, item) for item in data]
    return data
