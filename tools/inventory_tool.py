import sqlite3
from pathlib import Path
from contextlib import closing
from security.eligibility import assess_eligibility

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"

MAX_RESULTS = 10

ALLOWED_FUEL_TYPES = {"Petrol", "Diesel", "Hybrid", "Electric"}

MAX_PRICE_PENCE = 1_000_000

ALLOWED_VEHICLE_CATEGORIES = {"Hatchback", "Saloon", "SUV"}
MAX_SEARCH_LENGTH = 50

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
    
    # SECURITY: Reject invalid search parameters before database access.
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
        
    conditions = ["available = 1"]
    parameters = []

    if (age is None) != (licence_months is None):
        raise ValueError("Both customer attributes are required.")

    if age is not None:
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

    parameters.append(MAX_RESULTS + 1)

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