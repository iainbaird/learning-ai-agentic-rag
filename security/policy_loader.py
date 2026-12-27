import json
from pathlib import Path

POLICY_PATH = (
    Path(__file__).resolve().parent.parent
    / "policies"
    / "eligibility_policy.json"
)
def validate_eligibility_policy(policy: dict) -> None:
    required_fields = {
        "policy_id",
        "version",
        "minimum_age",
        "minimum_licence_months",
        "restricted_age_group"
    }

    if not isinstance(policy, dict):
        raise ValueError("Policy must be a JSON object.")

    if set(policy.keys()) != required_fields:
        raise ValueError("Invalid policy structure.")

    if policy["policy_id"] != "POL-001":
        raise ValueError("Unexpected policy identifier.")

    if not isinstance(policy["version"], str) or not policy["version"].strip():
        raise ValueError("Invalid policy version.")

    for field in ("minimum_age", "minimum_licence_months"):
        if type(policy[field]) is not int or policy[field] <= 0:
            raise ValueError(f"Invalid policy value: {field}")

    restricted = policy["restricted_age_group"]

    required_restrictions = {
        "minimum_age",
        "maximum_age",
        "max_engine_capacity_cc",
        "max_electric_power_kw"
    }

    if not isinstance(restricted, dict):
        raise ValueError("Invalid restricted age group.")

    if set(restricted.keys()) != required_restrictions:
        raise ValueError("Invalid restriction structure.")

    for field in required_restrictions:
        if type(restricted[field]) is not int or restricted[field] <= 0:
            raise ValueError(f"Invalid restriction value: {field}")

    if restricted["minimum_age"] != policy["minimum_age"]:
        raise ValueError("Inconsistent minimum age restrictions.")

    if restricted["maximum_age"] < restricted["minimum_age"]:
        raise ValueError("Invalid restricted age range.")

def load_eligibility_policy() -> dict:
    with POLICY_PATH.open("r", encoding="utf-8") as file:
        policy = json.load(file)

    validate_eligibility_policy(policy)

    return policy