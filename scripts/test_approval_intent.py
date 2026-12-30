from app.services.approval_intent import classify_approval_intent


CASES = [
    # Persian: information requests
    ("شرایط بازپرداخت من چیست؟", False),
    ("آیا امکان بازپرداخت وجود دارد؟", False),
    ("چطور می‌توانم درخواست بازپرداخت بدهم؟", False),

    # Persian: explicit actions
    ("لطفاً بازپرداخت من را انجام بده.", True),
    ("درخواست بازپرداخت را ثبت کن.", True),
    ("می‌خواهم درخواست بازپرداخت ثبت کنم.", True),
    ("لطفاً پول من را برگردان.", True),

    # Persian: negative and hypothetical
    ("بازپرداخت را انجام نده.", False),
    ("نمی‌خواهم بازپرداخت انجام شود.", False),
    ("اگر بازپرداخت انجام شود چه اتفاقی می‌افتد؟", False),

    # English: information requests
    ("What is your refund policy?", False),
    ("How can I request a refund?", False),

    # English: explicit actions
    ("Please process my refund.", True),
    ("I want to request a refund.", True),
    ("Please issue a refund.", True),

    # English: negative and hypothetical
    ("Do not process my refund.", False),
    ("I don't want a refund.", False),
    ("What happens if you issue a refund?", False),

    # Unrelated
    ("وضعیت سفارش من را بررسی کن.", False),
    ("Hello, I need help.", False),
]


def main():
    failures = []

    for message, expected in CASES:
        result = classify_approval_intent(message)
        actual = result.requires_approval

        status = "PASS" if actual == expected else "FAIL"
        print(f"{status}: {message} -> {actual}")

        if actual != expected:
            failures.append((message, expected, actual))

    print(f"\nTOTAL: {len(CASES)}")
    print(f"PASSED: {len(CASES) - len(failures)}")
    print(f"FAILED: {len(failures)}")

    assert not failures, f"Approval intent failures: {failures}"

    print("APPROVAL_INTENT_TESTS_PASSED")


if __name__ == "__main__":
    main()