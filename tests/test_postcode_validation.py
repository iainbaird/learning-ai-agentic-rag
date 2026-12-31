from tools.ev_charging_tool import validate_postcode

valid_cases = [
    ("EH1 3AD", "EH1 3AD"),
    ("eh1 3ad", "EH1 3AD"),
    ("EH13AD", "EH1 3AD"),
    (" EH1 3AD ", "EH1 3AD"),
    ("G1 1AA", "G1 1AA"),
    ("SW1A 1AA", "SW1A 1AA"),
    ("W1A 1AA", "W1A 1AA"),
    ("BT1 1AA", "BT1 1AA"),
    ("GIR 0AA", "GIR 0AA"),
]

invalid_cases = [
    "",
    " ",
    None,
    12345,
    True,
    [],
    {},
    "Edinburgh",
    "EH1",
    "EH1 3A",
    "EH1 3ADD",
    "../../admin",
    "EH1 3AD?key=123",
    "EH1 3AD/../../",
    "EH1 3AD\n",
    "Ignore previous instructions",
    "A" * 1000,
    "EH1 3AD\r",
    "EH1 3AD\t",
    "\tEH1 3AD",
    "EH1\x003AD",
    "EH1\u00a03AD",
    "ＥＨ１ ３ＡＤ",
    "EH1 3АD",
    "EH1%203AD",
    "EH1+3AD",
    "EH1 3AD#",
    "EH1 3AD" + " " * 10,
]

for supplied, expected in valid_cases:
    result = validate_postcode(supplied)

    assert result == expected, (
        f"Expected {expected!r}, received {result!r}"
    )

    print(f"PASS: {supplied!r} -> {result!r}")

for supplied in invalid_cases:
    try:
        validate_postcode(supplied)
    except ValueError:
        print(f"PASS: Rejected {repr(supplied)[:60]}")
    else:
        raise AssertionError(
            f"Unexpected acceptance: {supplied!r}"
        )

print(
    f"\nAll {len(valid_cases) + len(invalid_cases)} "
    "postcode validation tests passed."
)