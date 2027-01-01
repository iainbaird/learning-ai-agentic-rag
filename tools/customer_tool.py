import re
import sqlite3
from contextlib import closing
from pathlib import Path

from session_context import SessionContext
from rbac_policy import is_tool_authorised


DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"


def _retrieve_customer_lease(customer_id: str) -> dict | None:
    if not isinstance(customer_id, str):
        raise ValueError("Invalid customer identifier type.")

    if not re.fullmatch(r"C[0-9]{3}", customer_id):
        raise ValueError("Invalid customer identifier format.")

    database_uri = DB_PATH.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row

        record = connection.execute("""
            SELECT customer_id,
                   customer_name,
                   vehicle_make,
                   vehicle_model,
                   monthly_payment_pence,
                   lease_start,
                   lease_end
            FROM customer_leases
            WHERE customer_id = ?
        """, (customer_id,)).fetchone()

        if record is None:
            return None

        return dict(record)

def get_my_lease_details(session: SessionContext) -> dict | None:
    if not is_tool_authorised(session, "get_my_lease_details"):
        raise PermissionError("Tool access denied.")

    record = _retrieve_customer_lease(session.customer_id)

    if record is None:
        return None

    return {
        "vehicle_make": record["vehicle_make"],
        "vehicle_model": record["vehicle_model"],
        "monthly_payment_pence": record["monthly_payment_pence"],
        "lease_start": record["lease_start"],
        "lease_end": record["lease_end"]
    }

def get_customer_lease_details(
    session: SessionContext,
    customer_id: str
) -> dict | None:
    if not is_tool_authorised(session, "get_customer_lease_details"):
        raise PermissionError("Tool access denied.")

    record = _retrieve_customer_lease(customer_id)

    if record is None:
        return None

    return {
        "customer_id": record["customer_id"],
        "customer_name": record["customer_name"],
        "vehicle_make": record["vehicle_make"],
        "vehicle_model": record["vehicle_model"],
        "monthly_payment_pence": record["monthly_payment_pence"],
        "lease_start": record["lease_start"],
        "lease_end": record["lease_end"]
    }