import json
from security.policy_loader import load_eligibility_policy
from copy import deepcopy
from security.policy_loader import validate_eligibility_policy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tests.test_eligibility import make_policy


def test_policy_loading():

    with TemporaryDirectory() as temp_dir:

        test_path = Path(temp_dir) / "test_policy.json"

        for version, age in (("1.0", 21), ("1.1", 22)):

            expected = make_policy(age, version)

            test_path.write_text(
                json.dumps(expected),
                encoding="utf-8"
            )

            with patch(
                "security.policy_loader.POLICY_PATH",
                test_path
            ):
                policy = load_eligibility_policy()

            assert policy == expected

            print(f"PASS: Policy version {version} loaded correctly.")

def test_invalid_policies():
    original = make_policy()

    test_cases = [
        ("Missing field", {"minimum_age": None}),
        ("Negative minimum age", {"minimum_age": -21}),
        ("Boolean minimum age", {"minimum_age": True}),
        ("Incorrect licence type", {"minimum_licence_months": "12"}),
        ("Unexpected policy identifier", {"policy_id": "POL-999"}),
        ("Empty version", {"version": ""}),
        ("Unexpected field", {"override": True})
    ]

    for description, changes in test_cases:
        policy = deepcopy(original)

        for field, value in changes.items():
            if value is None:
                policy.pop(field)
            else:
                policy[field] = value

        try:
            validate_eligibility_policy(policy)
        except ValueError:
            print(f"PASS: {description} rejected.")
        else:
            raise AssertionError(
                f"Invalid policy accepted: {description}"
            )

def test_invalid_restrictions():
    original = make_policy()

    test_cases = [
        ("Missing power limit", {"max_electric_power_kw": None}),
        ("Negative engine limit", {"max_engine_capacity_cc": -1600}),
        ("Zero power limit", {"max_electric_power_kw": 0}),
        ("Boolean power limit", {"max_electric_power_kw": True}),
        ("Incorrect engine type", {"max_engine_capacity_cc": "1600"}),
        ("Inconsistent minimum age", {"minimum_age": 22}),
        ("Invalid age range", {"maximum_age": 19}),
        ("Unexpected restriction", {"override": True})
    ]

    for description, changes in test_cases:
        policy = deepcopy(original)
        restricted = policy["restricted_age_group"]

        for field, value in changes.items():
            if value is None:
                restricted.pop(field)
            else:
                restricted[field] = value

        try:
            validate_eligibility_policy(policy)
        except ValueError:
            print(f"PASS: {description} rejected.")
        else:
            raise AssertionError(
                f"Invalid restriction accepted: {description}"
            )

def test_policy_loading_failures():
    invalid_policy = make_policy()
    invalid_policy["minimum_age"] = -21

    test_cases = [
        ("Missing configuration", None, FileNotFoundError),
        ("Malformed JSON", '{"minimum_age":', json.JSONDecodeError),
        ("Invalid policy", json.dumps(invalid_policy), ValueError)
    ]

    with TemporaryDirectory() as temp_dir:
        for description, content, expected_error in test_cases:
            test_path = Path(temp_dir) / "test_policy.json"

            test_path.unlink(missing_ok=True)

            if content is not None:
                test_path.write_text(content, encoding="utf-8")

            with patch("security.policy_loader.POLICY_PATH", test_path):
                try:
                    load_eligibility_policy()

                except expected_error:
                    print(f"PASS: {description} rejected.")

                else:
                    raise AssertionError(
                        f"Unsafe policy loading: {description}"
                    )

if __name__ == "__main__":
    test_policy_loading()
    test_invalid_policies()
    test_invalid_restrictions()
    test_policy_loading_failures()