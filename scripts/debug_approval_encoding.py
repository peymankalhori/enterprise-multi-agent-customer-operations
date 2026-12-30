import re

from app.services.approval_intent import (
    normalize_text,
    PERSIAN_ACTION_PATTERNS,
    classify_approval_intent,
)

message = "لطفاً بازپرداخت وجه من را انجام بده."
text = normalize_text(message)

print("NORMALIZED:", repr(text))

for pattern in PERSIAN_ACTION_PATTERNS:
    print("MATCH:", bool(re.search(pattern, text)))

print("RESULT:", classify_approval_intent(message))
