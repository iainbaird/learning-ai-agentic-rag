from tools.web_search_tool import validate_search_results


VALID_RESULT = {
    "title": "Kia EV6 Review",
    "href": "https://example.com/kia-ev6",
    "body": "Estimated driving range of 280 miles."
}


def test_valid_result():

    assert validate_search_results([VALID_RESULT]) == [VALID_RESULT]

    print("PASS: Valid result retained.")


def test_invalid_results():

    cases = [
        ("Invalid result type", "invalid"),
        ("Missing field", {"title": "Kia EV6"}),
        ("Invalid title type", {**VALID_RESULT, "title": 123}),
        ("Invalid body type", {**VALID_RESULT, "body": None}),
        ("Invalid URL type", {**VALID_RESULT, "href": 123}),
        ("Empty title", {**VALID_RESULT, "title": " "}),
        ("Empty body", {**VALID_RESULT, "body": ""}),
        ("Missing hostname", {**VALID_RESULT, "href": "https://"}),
        ("Invalid scheme", {**VALID_RESULT, "href": "file:///secret.txt"}),
        ("JavaScript URL", {**VALID_RESULT, "href": "javascript:alert(1)"}),
        ("Embedded credentials", {
            **VALID_RESULT,
            "href": "https://user:password@example.com"
        }),
        ("Invalid port", {
            **VALID_RESULT,
            "href": "https://example.com:99999"
        }),
        ("Excessive URL length", {
            **VALID_RESULT,
            "href": "https://example.com/" + "a" * 2048
        })
    ]

    for description, invalid_result in cases:

        results = validate_search_results([
            invalid_result,
            VALID_RESULT
        ])

        assert results == [VALID_RESULT]

        print(f"PASS: {description} rejected; valid result retained.")


def test_output_limits():

    result = {
        **VALID_RESULT,
        "title": "a" * 300,
        "body": "b" * 1700,
        "unexpected_field": "Unnecessary data"
    }

    validated = validate_search_results([result])[0]

    assert len(validated["title"]) == 200
    print("PASS: Title length restricted.")

    assert len(validated["body"]) == 1500
    print("PASS: Snippet length restricted.")

    assert set(validated.keys()) == {"title", "href", "body"}
    print("PASS: Unexpected fields removed.")

    assert len(validate_search_results([VALID_RESULT] * 10)) == 5
    print("PASS: Maximum result count enforced.")


def test_empty_results():

    assert validate_search_results([]) == []
    print("PASS: Empty response accepted.")

    assert validate_search_results([None, 123, {}]) == []
    print("PASS: All invalid results discarded.")


def test_invalid_response():

    try:
        validate_search_results({"results": [VALID_RESULT]})

    except ValueError:
        print("PASS: Invalid overall response rejected.")

    else:
        raise AssertionError("Expected response rejection.")


if __name__ == "__main__":

    test_valid_result()
    test_invalid_results()
    test_output_limits()
    test_empty_results()
    test_invalid_response()

    print("\nAll web search output validation tests passed.")
