from tools.ev_charging_tool import normalise_stations

passed = 0


def make_station(station_id, distance):

    return {
        "ID": station_id,
        "AddressInfo": {
            "Title": f"Charging Station {station_id}",
            "AddressLine1": "St James Square",
            "Postcode": "EH1 3AD",
            "Distance": distance,
            "DistanceUnit": 1
        }
    }


result = normalise_stations([make_station(1, 0.5)])

assert len(result) == 1
assert result[0]["station_id"] == 1

print("PASS: Valid station retained")
passed += 1


assert normalise_stations([]) == []

print("PASS: Empty station list")
passed += 1


stations = [
    make_station(1, 3),
    make_station(2, 1),
    make_station(3, 2)
]

result = normalise_stations(stations)

assert [s["station_id"] for s in result] == [2, 3, 1]

print("PASS: Stations sorted by distance")
passed += 1


stations = [
    make_station(1, 3),
    make_station(1, 1),
    make_station(2, 2)
]

result = normalise_stations(stations)

assert len(result) == 2
assert result[0]["station_id"] == 1
assert result[0]["distance_km"] == 1

print("PASS: Duplicate station IDs removed")
passed += 1


stations = [
    make_station(1, 1),
    make_station(2, 1)
]

assert len(normalise_stations(stations)) == 2

print("PASS: Distinct stations at same location retained")
passed += 1


stations = [
    make_station(i, i / 10)
    for i in range(10, 0, -1)
]

result = normalise_stations(stations)

assert len(result) == 5
assert [s["station_id"] for s in result] == [1, 2, 3, 4, 5]

print("PASS: Five nearest stations retained")
passed += 1


stations = [
    make_station(1, 0.5),
    make_station(2, 5),
    make_station(3, 5.001),
    make_station(4, 10)
]

result = normalise_stations(stations)

assert [s["station_id"] for s in result] == [1, 2]

print("PASS: Stations outside search radius excluded")
passed += 1


stations = [
    None,
    {},
    "invalid",
    make_station(1, 0.5),
    make_station(-1, 1)
]

result = normalise_stations(stations)

assert len(result) == 1
assert result[0]["station_id"] == 1

print("PASS: Valid station retained among malformed records")
passed += 1


stations = [
    None,
    {},
    make_station(-1, 1),
    make_station(1, 6)
]

assert normalise_stations(stations) == []

print("PASS: All invalid stations excluded")
passed += 1


stations = [make_station(1, 0.1)] * 10

stations.extend([
    make_station(i, i / 10)
    for i in range(2, 8)
])

result = normalise_stations(stations)

assert len(result) == 5
assert [s["station_id"] for s in result] == [1, 2, 3, 4, 5]

print("PASS: Deduplication performed before output limit")
passed += 1


for value in (None, {}, "invalid", 123, True):

    try:
        normalise_stations(value)
    except ValueError:
        print(f"PASS: Rejected invalid station list {value!r}")
        passed += 1
    else:
        raise AssertionError("Invalid station list accepted")


print(f"\nAll {passed} station list tests passed.")