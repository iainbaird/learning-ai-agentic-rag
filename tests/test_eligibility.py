from security.eligibility import assess_eligibility
from unittest.mock import patch
from security.policy_loader import load_eligibility_policy


def test_eligibility_boundaries():
    test_cases = [
        (20, 24, False, None),
        (21, 11, False, None),
        (21, 12, True, True),
        (22, 12, True, True),
        (23, 12, True, True),
        (24, 12, True, True),
        (25, 11, False, None),
        (25, 12, True, False),
        (26, 12, True, False),
        (40, 240, True, False)
    ]

    for age, months, eligible, restricted in test_cases:
        result = assess_eligibility(age, months)

        assert result["eligible"] is eligible
        assert result.get("restricted") is restricted

        if restricted:
            assert result["max_engine_capacity_cc"] == 1600
            assert result["max_electric_power_kw"] == 150
        else:
            assert "max_engine_capacity_cc" not in result
            assert "max_electric_power_kw" not in result

        print(f"PASS: Age {age}, licence {months} months.")

def test_invalid_customer_attributes():
    test_cases = [
        (-1, 12),
        (121, 12),
        ("21", 12),
        (21.5, 12),
        (True, 12),
        (None, 12),
        (21, -1),
        (21, "12"),
        (21, 12.5),
        (21, True),
        (21, None),
        (21, 300)
    ]

    for age, months in test_cases:
        with patch(
            "security.eligibility.load_eligibility_policy"
        ) as loader:

            try:
                assess_eligibility(age, months)

            except ValueError:
                loader.assert_not_called()

                print(
                    f"PASS: Rejected age={age!r}, "
                    f"licence_months={months!r}"
                )

            else:
                raise AssertionError(
                    f"Invalid attributes accepted: {age}, {months}"
                )

def test_policy_change():
    policy = load_eligibility_policy()

    policy["version"] = "1.1"
    policy["restricted_age_group"]["maximum_age"] = 26
    policy["restricted_age_group"]["max_engine_capacity_cc"] = 1800
    policy["restricted_age_group"]["max_electric_power_kw"] = 180

    with patch(
        "security.eligibility.load_eligibility_policy",
        return_value=policy
    ):
        result = assess_eligibility(25, 24)

        assert result["eligible"] is True
        assert result["restricted"] is True
        assert result["max_engine_capacity_cc"] == 1800
        assert result["max_electric_power_kw"] == 180

        result = assess_eligibility(27, 24)

        assert result["eligible"] is True
        assert result["restricted"] is False

    print("PASS: Modified policy restrictions applied.")
    print("PASS: Modified age boundary enforced.")

    result = assess_eligibility(25, 24)

    assert result["restricted"] is False

    print("PASS: Original policy remains unchanged.")


if __name__ == "__main__":
    test_eligibility_boundaries()
    test_invalid_customer_attributes()
    test_policy_change()