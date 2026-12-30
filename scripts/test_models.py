from app.database.base import Base
import app.models

EXPECTED_TABLES = {
    "customers",
    "orders",
    "payments",
    "support_tickets",
    "workflow_runs",
    "agent_executions",
    "tool_executions",
    "approval_requests",
    "conversation_messages",
}


def main():
    actual_tables = set(Base.metadata.tables.keys())

    print("\n=== REGISTERED DATABASE TABLES ===")

    for table_name in sorted(actual_tables):
        print(f"[OK] {table_name}")

    missing = EXPECTED_TABLES - actual_tables

    if missing:
        raise RuntimeError(f"Missing tables: {sorted(missing)}")

    print("\nTABLE COUNT:", len(actual_tables))
    print("MODEL_REGISTRATION_PASSED")


if __name__ == "__main__":
    main()