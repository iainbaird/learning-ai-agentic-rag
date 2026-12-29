import sqlite3
from pathlib import Path
from contextlib import closing
from security.eligibility import assess_eligibility
from datetime import date, timedelta

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"

MAX_RESULTS = 10

ALLOWED_FUEL_TYPES = {"Petrol", "Diesel", "Hybrid", "Electric"}

MAX_PRICE_PENCE = 1_000_000

ALLOWED_VEHICLE_CATEGORIES = {"Hatchback", "Saloon", "SUV"}
MAX_SEARCH_LENGTH = 50

UPCOMING_WINDOW_DAYS = 60

def _validate_search_parameters(
    fuel_type: str | None,
    max_monthly_price_pence: int | None,
    manufacturer: str | None,
    model: str | None,
    vehicle_category: str | None
) -> None:

    if fuel_type is not None:
        if not isinstance(fuel_type, str):
            raise TypeError("Fuel type must be a string.")

        if fuel_type not in ALLOWED_FUEL_TYPES:
            raise ValueError("Unsupported fuel type.")

    if max_monthly_price_pence is not None:
        if type(max_monthly_price_pence) is not int:
            raise TypeError("Maximum price must be an integer.")

        if not 0 <= max_monthly_price_pence <= MAX_PRICE_PENCE:
            raise ValueError("Maximum price outside permitted range.")

    for value in (manufacturer, model):
        if value is not None:
            if not isinstance(value, str):
                raise TypeError("Search value must be a string.")

            if not value.strip() or len(value) > MAX_SEARCH_LENGTH:
                raise ValueError("Invalid search value length.")

    if vehicle_category is not None:
        if not isinstance(vehicle_category, str):
            raise TypeError("Vehicle category must be a string.")

        if vehicle_category not in ALLOWED_VEHICLE_CATEGORIES:
            raise ValueError("Unsupported vehicle category.")

def _build_eligibility_conditions(
    age: int | None,
    licence_months: int | None,
    conditions: list,
    parameters: list
) -> dict | None:

    if (age is None) != (licence_months is None):
        raise ValueError("Both customer attributes are required.")

    if age is None:
        return None

    eligibility = assess_eligibility(age, licence_months)

    if not eligibility["eligible"]:
        return {
            "results": [],
            "truncated": False,
            "eligible": False,
            "reason": eligibility["reason"]
        }

    if eligibility["restricted"]:
        conditions.append("""
            (
                (fuel_type IN ('Petrol', 'Diesel', 'Hybrid')
                    AND engine_capacity_cc <= ?)
                OR
                (fuel_type = 'Electric'
                    AND power_kw <= ?)
            )
        """)

        parameters.extend([
            eligibility["max_engine_capacity_cc"],
            eligibility["max_electric_power_kw"]
        ])

    return None

def _build_search_conditions(
    fuel_type: str | None,
    max_monthly_price_pence: int | None,
    manufacturer: str | None,
    model: str | None,
    vehicle_category: str | None,
    conditions: list,
    parameters: list
) -> None:

    if fuel_type is not None:
        conditions.append("fuel_type = ?")
        parameters.append(fuel_type)

    if max_monthly_price_pence is not None:
        conditions.append("monthly_price_pence <= ?")
        parameters.append(max_monthly_price_pence)

    if manufacturer is not None:
        conditions.append("manufacturer = ? COLLATE NOCASE")
        parameters.append(manufacturer.strip())

    if model is not None:
        conditions.append("model = ? COLLATE NOCASE")
        parameters.append(model.strip())

    if vehicle_category is not None:
        conditions.append("vehicle_category = ?")
        parameters.append(vehicle_category)

def _execute_inventory_query(
    query: str,
    parameters: list
) -> dict:

    parameters = [*parameters, MAX_RESULTS + 1]

    database_uri = DB_PATH.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        records = connection.execute(query, parameters).fetchall()

    return {
        "results": [
            dict(record) for record in records[:MAX_RESULTS]
        ],
        "truncated": len(records) > MAX_RESULTS
    }

def get_available_vehicles(
    fuel_type: str | None = None,
    max_monthly_price_pence: int | None = None,
    *,
    manufacturer: str | None = None,
    model: str | None = None,
    vehicle_category: str | None = None,
    age: int | None = None,
    licence_months: int | None = None
) -> dict:

    _validate_search_parameters(
        fuel_type,
        max_monthly_price_pence,
        manufacturer,
        model,
        vehicle_category
        )
        
    conditions = ["available = 1"]
    parameters = []

    rejection = _build_eligibility_conditions(
        age,
        licence_months,
        conditions,
        parameters
    )

    if rejection is not None:
        return rejection

    _build_search_conditions(
        fuel_type,
        max_monthly_price_pence,
        manufacturer,
        model,
        vehicle_category,
        conditions,
        parameters
    )

    query = """
        SELECT manufacturer, model, vehicle_category,
               fuel_type, engine_capacity_cc,
               power_kw, monthly_price_pence
        FROM vehicles
        WHERE
    """ + " AND ".join(conditions) + """
        ORDER BY monthly_price_pence ASC, vehicle_id ASC
        LIMIT ?
    """

    return _execute_inventory_query(query, parameters)

def get_upcoming_vehicles(
    fuel_type: str | None = None,
    max_monthly_price_pence: int | None = None,
    *,
    manufacturer: str | None = None,
    model: str | None = None,
    vehicle_category: str | None = None,
    age: int | None = None,
    licence_months: int | None = None
) -> dict:

    _validate_search_parameters(
        fuel_type,
        max_monthly_price_pence,
        manufacturer,
        model,
        vehicle_category
    )

    today = date.today()
    end_date = today + timedelta(days=UPCOMING_WINDOW_DAYS)

    conditions = [
        "available = 0",
        "expected_available_date IS NOT NULL",
        "date(expected_available_date, '+0 days') = expected_available_date",
        "expected_available_date BETWEEN ? AND ?"
    ]

    parameters = [
        today.isoformat(),
        end_date.isoformat()
    ]

    rejection = _build_eligibility_conditions(
        age,
        licence_months,
        conditions,
        parameters
    )

    if rejection is not None:
        return rejection

    _build_search_conditions(
        fuel_type,
        max_monthly_price_pence,
        manufacturer,
        model,
        vehicle_category,
        conditions,
        parameters
    )

    query = """
        SELECT manufacturer, model, vehicle_category,
               fuel_type, engine_capacity_cc,
               power_kw, monthly_price_pence,
               expected_available_date
        FROM vehicles
        WHERE
    """ + " AND ".join(conditions) + """
        ORDER BY expected_available_date ASC,
                 monthly_price_pence ASC,
                 vehicle_id ASC
        LIMIT ?
    """

    return _execute_inventory_query(query, parameters)

def get_alternative_vehicles(
    fuel_type: str | None = None,
    max_monthly_price_pence: int | None = None,
    *,
    manufacturer: str | None = None,
    model: str | None = None,
    vehicle_category: str | None = None,
    age: int | None = None,
    licence_months: int | None = None
) -> dict:

    _validate_search_parameters(
        fuel_type,
        max_monthly_price_pence,
        manufacturer,
        model,
        vehicle_category
    )

    if manufacturer is None and model is None:
        raise ValueError("No vehicle preferences to relax.")

    return get_available_vehicles(
        fuel_type=fuel_type,
        max_monthly_price_pence=max_monthly_price_pence,
        vehicle_category=vehicle_category,
        age=age,
        licence_months=licence_months
    )