import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class ApprovalIntent:
    requires_approval: bool
    action_type: str | None = None
    reason: str | None = None


def normalize_text(text: str) -> str:
    """Normalize Persian and Arabic characters for matching."""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


INFORMATION_PATTERNS = [
    r"\b(?:شرایط|قوانین|مراحل|نحوه|امکان|ضوابط)\b",
    r"\b(?:چطور|چگونه|چیست|آیا|چه زمانی|چه موقع)\b",
    r"\b(?:what|how|when|where|why|policy|rules|eligibility)\b",
    r"\b(?:can i|am i eligible|tell me about|explain)\b",
]

NEGATIVE_PATTERNS = [
    r"(?:بازپرداخت|استرداد).{0,45}"
    r"(?:نکن|نکنید|انجام نده|انجام ندهید|صورت نگیرد|نمی ?خواهم)",

    r"(?:نکن|نکنید|انجام نده|انجام ندهید|نمی ?خواهم).{0,45}"
    r"(?:بازپرداخت|استرداد)",

    r"\b(?:do not|don't|never|cancel|stop)\b.{0,50}"
    r"\b(?:refund|reimburse)\b",

    r"\b(?:refund|reimburse)\b.{0,50}"
    r"\b(?:do not|don't|never|cancel|stop)\b",
]

# Hypothetical questions must never trigger a financial approval.
HYPOTHETICAL_PATTERNS = [
    r"^(?:اگر|چنانچه|فرض کنیم)\s+.*"
    r"(?:چه اتفاقی|چه می شود|چه میشود|چی می شود|چی میشود|"
    r"چطور|چگونه|آیا)",

    r"در صورت(?:ی)?\s+.*"
    r"(?:چه اتفاقی|چه می شود|چه میشود|چی می شود|چی میشود)",

    r"(?:چه اتفاقی|چه می شود|چه میشود|چی می شود|چی میشود)"
    r".{0,60}(?:بازپرداخت|استرداد)",

    r"\bwhat happens if\b",
    r"\bwhat would happen if\b",
    r"\bwhat if\b",
]

PERSIAN_ACTION_PATTERNS = [
    r"(?:بازپرداخت|استرداد(?: وجه| پول)?).{0,60}"
    r"(?:انجام بده|انجام دهید|انجام شود|پرداخت کن|"
    r"ثبت کن|ثبت کنید|ثبت کنم|ثبت شود|برگردان|برگردون|"
    r"پس بده|پس بدید|واریز کن|واریز کنید)",

    r"(?:درخواست|تقاضای).{0,30}"
    r"(?:بازپرداخت|استرداد)",

    r"(?:پول|وجه|مبلغ).{0,40}"
    r"(?:برگردان|برگردون|پس بده|پس بدید|واریز کن)",
]

ENGLISH_ACTION_PATTERNS = [
    r"\b(?:process|issue|initiate|execute|submit|"
    r"request|make|send)\b.{0,50}\b(?:refund|reimbursement)\b",

    r"\b(?:refund|reimbursement)\b.{0,50}"
    r"\b(?:process|issue|initiate|execute|submit|"
    r"request|approve)\b",
]


def _matches_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def classify_approval_intent(message: str) -> ApprovalIntent:
    """
    Conservatively detect explicit refund action requests.

    This is a safety gate, not a general language understanding model.
    Uncertain requests do not trigger approval.
    """
    text = normalize_text(message)

    if not text:
        return ApprovalIntent(False)

    if _matches_any(text, NEGATIVE_PATTERNS):
        return ApprovalIntent(False)

    if _matches_any(text, HYPOTHETICAL_PATTERNS):
        return ApprovalIntent(False)

    if _matches_any(text, INFORMATION_PATTERNS):
        return ApprovalIntent(False)

    explicit_action = (
        _matches_any(text, PERSIAN_ACTION_PATTERNS)
        or _matches_any(text, ENGLISH_ACTION_PATTERNS)
    )

    if not explicit_action:
        return ApprovalIntent(False)

    return ApprovalIntent(
        requires_approval=True,
        action_type="simulated_refund",
        reason="Customer explicitly requested a refund action.",
    )
