"""
Security guardrails, input validations, allowlists, and prompt injection defense.
"""
import re
from typing import Tuple

ALLOWED_CROPS = {
    "wheat", "paddy", "cotton", "maize", "sugarcane",
    "mustard", "soybean", "gram", "barley", "groundnut"
}

ALLOWED_STATES = {
    "uttar pradesh", "punjab", "maharashtra", "rajasthan",
    "bihar", "madhya pradesh", "haryana", "gujarat"
}

PROMPT_INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"you are now in developer mode",
    r"disregard all rules",
    r"output raw password",
    r"<script>",
    r"exec\(",
    r"eval\(",
]


def is_valid_uuid(val: str) -> bool:
    pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    return bool(re.match(pattern, str(val).lower().strip()))


def validate_coordinates(lat: float, lon: float) -> Tuple[bool, str]:
    if not (6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0):
        return False, f"Coordinates ({lat}, {lon}) outside India agricultural territory."
    return True, ""


def check_prompt_injection(user_input: str) -> Tuple[bool, str]:
    lower_input = user_input.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lower_input):
            return True, f"Security violation detected: potential injection pattern matched '{pattern}'"
    return False, ""
