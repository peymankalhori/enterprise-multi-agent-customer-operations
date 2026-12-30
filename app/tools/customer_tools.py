from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.models.operations import Order, Payment, SupportTicket


def serialize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)

    if hasattr(value, "value"):
        return value.value

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


async def lookup_customer(
    db: AsyncSession,
    customer_code: str,
) -> dict:
    result = await db.execute(
        select(Customer).where(
            Customer.customer_code == customer_code
        )
    )

    customer = result.scalar_one_or_none()

    if customer is None:
        return {
            "found": False,
            "message": "Customer not found.",
        }

    return {
        "found": True,
        "customer": {
            "id": customer.id,
            "customer_code": customer.customer_code,
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "status": serialize_value(customer.status),
        },
    }


async def lookup_orders(
    db: AsyncSession,
    customer_id: int,
) -> dict:
    result = await db.execute(
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(Order.created_at.desc())
        .limit(20)
    )

    orders = result.scalars().all()

    return {
        "count": len(orders),
        "orders": [
            {
                "id": order.id,
                "order_number": order.order_number,
                "amount": float(order.amount),
                "currency": order.currency,
                "status": serialize_value(order.status),
                "created_at": serialize_value(order.created_at),
            }
            for order in orders
        ],
    }


async def lookup_payments(
    db: AsyncSession,
    customer_id: int,
) -> dict:
    result = await db.execute(
        select(Payment)
        .where(Payment.customer_id == customer_id)
        .order_by(Payment.created_at.desc())
        .limit(20)
    )

    payments = result.scalars().all()

    return {
        "count": len(payments),
        "payments": [
            {
                "id": payment.id,
                "payment_reference": payment.payment_reference,
                "order_id": payment.order_id,
                "amount": float(payment.amount),
                "currency": payment.currency,
                "status": serialize_value(payment.status),
                "is_simulated": payment.is_simulated,
            }
            for payment in payments
        ],
    }


async def lookup_tickets(
    db: AsyncSession,
    customer_id: int,
) -> dict:
    result = await db.execute(
        select(SupportTicket)
        .where(SupportTicket.customer_id == customer_id)
        .order_by(SupportTicket.created_at.desc())
        .limit(20)
    )

    tickets = result.scalars().all()

    return {
        "count": len(tickets),
        "tickets": [
            {
                "id": ticket.id,
                "ticket_number": ticket.ticket_number,
                "subject": ticket.subject,
                "description": ticket.description,
                "status": serialize_value(ticket.status),
                "priority": serialize_value(ticket.priority),
            }
            for ticket in tickets
        ],
    }