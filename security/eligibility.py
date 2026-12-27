from security.policy_loader import load_eligibility_policy


def assess_eligibility(age: int, licence_months: int) -> dict:

    if type(age) is not int or not 0 <= age <= 120:
        raise ValueError("Invalid customer age.")

    if type(licence_months) is not int:
        raise ValueError("Invalid licence duration.")

    if not 0 <= licence_months <= age * 12:
        raise ValueError("Invalid licence duration.")

    policy = load_eligibility_policy()

    if age < policy["minimum_age"]:
        return {
            "eligible": False,
            "reason": "Minimum age requirement not met."
        }

    if licence_months < policy["minimum_licence_months"]:
        return {
            "eligible": False,
            "reason": "Minimum licence duration not met."
        }

    restricted = policy["restricted_age_group"]

    if restricted["minimum_age"] <= age <= restricted["maximum_age"]:
        return {
            "eligible": True,
            "restricted": True,
            "max_engine_capacity_cc": restricted["max_engine_capacity_cc"],
            "max_electric_power_kw": restricted["max_electric_power_kw"]
        }

    return {
        "eligible": True,
        "restricted": False
    }