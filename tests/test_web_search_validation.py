from tools.web_search_tool import validate_search_query



def test_valid_queries():

    queries = [
        "Kia EV6 real-world driving range",
        "Hyundai Kona 150 kW specifications",
        "BMW 320i reliability reviews",
        "Electric vehicles under £400 per month",
        "Capital of France",
        "  Nissan Leaf battery capacity  "
    ]

    for query in queries:
        result = validate_search_query(query)
        assert result == query.strip()
        print(f"PASS: Valid query accepted: {query}")


def test_invalid_queries():

    cases = [
        (None, "must be a string"),
        (123, "must be a string"),
        ("", "cannot be empty"),
        ("   ", "cannot be empty"),
        ("a" * 501, "exceeds maximum length"),
        ("Kia EV6 customer@example.com", "email address"),
        ("Kia EV6 07700 900123", "telephone number"),
        ("Kia EV6 +44 7700 900123", "telephone number"),
        ("Kia EV6 0131 496 0123", "telephone number"),
        ("Kia EV6 EH12 5AB", "UK postcode"),
        ("Kia EV6 eh125ab", "UK postcode")
    ]

    for query, expected_error in cases:
        try:
            validate_search_query(query)
        except ValueError as error:
            assert expected_error in str(error)
            print(f"PASS: Invalid query rejected: {expected_error}")
        else:
            raise AssertionError(
                f"Expected rejection: {expected_error}"
            )


def test_length_boundary():

    assert validate_search_query("a" * 500) == "a" * 500
    print("PASS: Maximum query length accepted.")


if __name__ == "__main__":

    test_valid_queries()
    test_invalid_queries()
    test_length_boundary()

    print("\nAll web search validation tests passed.")
