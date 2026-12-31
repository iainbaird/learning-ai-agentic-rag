import re
import math
import requests
import os
from datetime import datetime

POSTCODE_PATTERN = re.compile(
    r"(?:GIR 0AA|[A-Z]{1,2}[0-9][A-Z0-9]? [0-9][A-Z]{2})"
)

POSTCODE_API_URL = "https://api.postcodes.io/postcodes"
REQUEST_TIMEOUT = 10
UK_COUNTRIES = {"England", "Scotland", "Wales", "Northern Ireland"}
OCM_API_URL = "https://api.openchargemap.io/v3/poi/"
SEARCH_RADIUS_KM = 5
MAX_STATIONS = 5
MAX_CONNECTION_TYPES = 10

EV_CHARGING_DISCLAIMER = (
    "Charging station information is provided by Open Charge Map "
    "and may be incomplete, outdated or inaccurate. "
    "Operational status, charging specifications and availability "
    "are not guaranteed. Please confirm current availability, "
    "compatibility and access restrictions with the charging "
    "network operator before travelling."
)

CONNECTOR_TYPES = {
    0: "Unknown",
    1: "Type 1 (J1772)",
    2: "CHAdeMO",
    3: "BS1363 3 Pin 13 Amp",
    4: "Blue Commando (2P+E)",
    5: "LP Inductive",
    6: "SP Inductive",
    7: "Avcon Connector",
    8: "Tesla (Roadster)",
    9: "NEMA 5-20R",
    10: "NEMA 14-30",
    11: "NEMA 14-50",
    13: "Europlug 2-Pin (CEE 7/16)",
    14: "NEMA 6-20",
    15: "NEMA 6-15",
    16: "CEE 3 Pin",
    17: "CEE 5 Pin",
    18: "CEE+ 7 Pin",
    21: "XLR Plug (4 pin)",
    22: "NEMA 5-15R",
    23: "CEE 7/5",
    24: "Wireless Charging",
    25: "Type 2 (Socket Only)",
    26: "SCAME Type 3C (Schneider-Legrand)",
    27: "NACS / Tesla Supercharger",
    28: "CEE 7/4 - Schuko - Type F",
    29: "Type I (AS 3112)",
    30: "Tesla (Model S/X)",
    31: "Tesla Battery Swap",
    32: "CCS (Type 1)",
    33: "CCS (Type 2)",
    34: "IEC 60309 3-pin",
    35: "IEC 60309 5-pin",
    36: "SCAME Type 3A (Low Power)",
    1036: "Type 2 (Tethered Connector)",
    1037: "T13 - SEC1011 (Swiss domestic 3-pin) - Type J",
    1038: "GB-T AC - GB/T 20234.2 (Socket)",
    1039: "GB-T AC - GB/T 20234.2 (Tethered Cable)",
    1040: "GB-T DC - GB/T 20234.3",
    1041: "Three Phase 5-Pin (AS/NZ 3123)",
    1042: "NEMA TT-30R",
    1043: "Type M",
    1044: "ChaoJi / CHAdeMO 3.x"
}

STATUS_TYPES = {
    0: "Unknown",
    10: "Currently Available (Automated Status)",
    20: "Currently In Use (Automated Status)",
    30: "Temporarily Unavailable",
    50: "Operational",
    75: "Partly Operational (Mixed)",
    100: "Not Operational",
    150: "Planned For Future Date",
    200: "Removed (Decommissioned)",
    210: "Removed (Duplicate Listing)"
}

def validate_postcode(postcode: str) -> str:

    if not isinstance(postcode, str):
        raise ValueError("Postcode must be a string")

    if len(postcode) > 16:
        raise ValueError("Postcode exceeds maximum input length")

    if not re.fullmatch(r"[A-Za-z0-9 ]+", postcode):
        raise ValueError("Postcode contains invalid characters")

    postcode = postcode.strip().upper().replace(" ", "")

    postcode = postcode[:-3] + " " + postcode[-3:]

    if not POSTCODE_PATTERN.fullmatch(postcode):
        raise ValueError("Invalid UK postcode format")

    return postcode

def resolve_postcode(postcode: str) -> dict:

    postcode = validate_postcode(postcode)

    try:
        response = requests.get(
            f"{POSTCODE_API_URL}/{postcode}",
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )
    except requests.exceptions.RequestException:
        raise RuntimeError("Postcode lookup service unavailable") from None

    if response.status_code != 200:
        raise ValueError("Postcode lookup unsuccessful")

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError("Invalid postcode API JSON response") from None

    if not isinstance(data, dict) or data.get("status") != 200:
        raise ValueError("Invalid postcode API response")

    result = data.get("result")

    if not isinstance(result, dict):
        raise ValueError("Invalid postcode result")

    if result.get("postcode") != postcode:
        raise ValueError("Postcode response mismatch")

    country = result.get("country")

    if not isinstance(country, str):
        raise ValueError("Invalid country type")

    if country not in UK_COUNTRIES:
        raise ValueError("Unsupported geographical location")

    latitude = result.get("latitude")
    longitude = result.get("longitude")

    for coordinate, minimum, maximum in (
        (latitude, -90, 90),
        (longitude, -180, 180)
    ):
        if type(coordinate) not in (int, float):
            raise ValueError("Invalid coordinate type")

        if not minimum <= coordinate <= maximum:
            raise ValueError("Coordinate outside valid range")

        if not math.isfinite(coordinate):
            raise ValueError("Invalid coordinate value")

    return {
        "latitude": latitude,
        "longitude": longitude
    }

def retrieve_charging_stations(postcode: str) -> list:

    api_key = os.getenv("OCM_API_KEY")

    if not api_key:
        raise RuntimeError("Charging station API key missing")

    location = resolve_postcode(postcode)

    headers = {
        "X-API-Key": api_key
    }

    params = {
        "output": "json",
        "countrycode": "GB",
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "distance": SEARCH_RADIUS_KM,
        "distanceunit": "KM",
        "maxresults": MAX_STATIONS,
        "compact": True,
        "verbose": False
    }

    try:
        response = requests.get(
            OCM_API_URL,
            headers=headers,
            params=params,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )
    except requests.exceptions.RequestException:
        raise RuntimeError(
            "Charging station service unavailable"
        ) from None

    if response.status_code != 200:
        raise RuntimeError("Charging station request unsuccessful")

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(
            "Invalid charging station API JSON response"
        ) from None

    if not isinstance(data, list):
        raise ValueError("Invalid charging station response")

    return data

def normalise_connections(connections: list) -> list:

    if not isinstance(connections, list):
        raise ValueError("Invalid connections structure")

    normalised = []
    seen = set()

    for connection in connections:

        if not isinstance(connection, dict):
            continue

        connector_id = connection.get("ConnectionTypeID")
        power = connection.get("PowerKW")

        if type(connector_id) is not int or connector_id < 0:
            continue

        if power is not None:

            if type(power) not in (int, float):
                continue

            if not 0 <= power <= 1000:
                continue

        connector_type = CONNECTOR_TYPES.get(
            connector_id, "Unknown"
        )

        signature = (connector_type, power)

        if signature in seen:
            continue

        seen.add(signature)

        normalised.append({
            "connector_type": connector_type,
            "power_kw": power
        })

        if len(normalised) >= MAX_CONNECTION_TYPES:
            break

    return normalised

def normalise_station(station: dict) -> dict:

    if not isinstance(station, dict):
        raise ValueError("Invalid station structure")

    station_id = station.get("ID")

    if type(station_id) is not int or station_id <= 0:
        raise ValueError("Invalid station ID")

    address_info = station.get("AddressInfo")

    if not isinstance(address_info, dict):
        raise ValueError("Invalid address structure")

    name = address_info.get("Title")
    address = address_info.get("AddressLine1")
    postcode = address_info.get("Postcode")
    distance = address_info.get("Distance")

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Invalid station name")

    if len(name) > 200:
        raise ValueError("Station name exceeds maximum length")

    if not isinstance(address, str) or not address.strip():
        raise ValueError("Invalid station address")

    if len(address) > 200:
        raise ValueError("Station address exceeds maximum length")

    postcode = validate_postcode(postcode)

    if type(distance) not in (int, float):
        raise ValueError("Invalid distance type")

    if not 0 <= distance <= SEARCH_RADIUS_KM:
        raise ValueError("Station outside permitted distance")

    if type(address_info.get("DistanceUnit")) is not int:
        raise ValueError("Invalid distance unit")

    if address_info["DistanceUnit"] != 1:
        raise ValueError("Unexpected distance unit")

    connections = station.get("Connections")

    if isinstance(connections, list):
        connections = normalise_connections(connections)
    else:
        connections = []

    charging_points = station.get("NumberOfPoints")

    if type(charging_points) is not int or charging_points < 0:
        charging_points = None

    status_id = station.get("StatusTypeID")

    if type(status_id) is int:
        status = STATUS_TYPES.get(status_id, "Unknown")
    else:
        status = "Unknown"

    recently_verified = station.get("IsRecentlyVerified")

    if type(recently_verified) is not bool:
        recently_verified = None

    last_verified = station.get("DateLastVerified")

    if isinstance(last_verified, str) and len(last_verified) <= 40:
        try:
            last_verified = datetime.fromisoformat(
                last_verified
            ).isoformat()
        except ValueError:
            last_verified = None
    else:
        last_verified = None

    return {
        "station_id": station_id,
        "name": name.strip(),
        "address": address.strip(),
        "postcode": postcode,
        "distance_km": round(distance, 3),
        "reported_charging_points": charging_points,
        "connections": connections,
        "status": status,
        "recently_verified": recently_verified,
        "last_verified": last_verified
    }

def normalise_stations(stations: list) -> list:

    if not isinstance(stations, list):
        raise ValueError("Invalid station list")

    normalised = []

    for station in stations:

        try:
            result = normalise_station(station)
        except ValueError:
            continue

        normalised.append(result)

    normalised.sort(
        key=lambda station: station["distance_km"]
    )

    unique_stations = []
    seen = set()

    for station in normalised:

        station_id = station["station_id"]

        if station_id in seen:
            continue

        seen.add(station_id)
        unique_stations.append(station)

        if len(unique_stations) >= MAX_STATIONS:
            break

    return unique_stations

def find_charging_stations(postcode: str) -> list:

    stations = retrieve_charging_stations(postcode)

    return normalise_stations(stations)