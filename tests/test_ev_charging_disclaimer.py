from agent import finalise_response
from security.source_registry import SourceRegistry
from tools.ev_charging_tool import EV_CHARGING_DISCLAIMER


def test_disclaimer_required():

    registry = SourceRegistry()
    content = "Charging stations were found."

    result = finalise_response(content, registry, True)

    assert result == f"{content}\n\n{EV_CHARGING_DISCLAIMER}"

    print("PASS: Mandatory disclaimer appended")


def test_disclaimer_not_required():

    registry = SourceRegistry()
    content = "The monthly leasing cost is £250."

    result = finalise_response(content, registry, False)

    assert result == content
    assert EV_CHARGING_DISCLAIMER not in result

    print("PASS: Unrelated response remains unchanged")


def test_empty_charging_results():

    registry = SourceRegistry()
    content = "No usable charging station records were found."

    result = finalise_response(content, registry, True)

    assert result == f"{content}\n\n{EV_CHARGING_DISCLAIMER}"

    print("PASS: Disclaimer appended to empty results response")


def test_llm_disclaimer_omission():

    registry = SourceRegistry()
    content = "Charging stations were found. No disclaimer is necessary."

    result = finalise_response(content, registry, True)

    assert result.endswith(EV_CHARGING_DISCLAIMER)

    print("PASS: Disclaimer enforced despite conflicting LLM content")


if __name__ == "__main__":
    test_disclaimer_required()
    test_disclaimer_not_required()
    test_empty_charging_results()
    test_llm_disclaimer_omission()