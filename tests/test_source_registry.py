from security.source_registry import SourceRegistry


RESULT = {
    "title": "Kia EV6 Review",
    "href": "https://example.com/kia-ev6",
    "body": "Estimated driving range of 280 miles."
}


def test_source_registration():

    registry = SourceRegistry()

    results = registry.register_results([RESULT])

    assert results[0]["source_id"] == "S1"
    print("PASS: Source identifier assigned.")

    assert set(results[0]) == {"source_id", "title", "body"}
    print("PASS: URL field excluded from LLM data.")

    assert registry.sources["S1"]["href"] == RESULT["href"]
    print("PASS: Original URL retained by application.")

    additional = registry.register_results([RESULT])

    assert additional[0]["source_id"] == "S2"
    print("PASS: Unique identifiers across searches.")

    new_registry = SourceRegistry()

    assert new_registry.register_results([RESULT])[0]["source_id"] == "S1"
    print("PASS: Identifiers reset for new enquiry.")


def test_reference_resolution():

    registry = SourceRegistry()
    registry.register_results([RESULT, RESULT])

    response = registry.resolve_references(
        "Estimated range of 280 miles [S1]."
    )

    assert response == (
        "Estimated range of 280 miles "
        "[S1](https://example.com/kia-ev6)."
    )

    print("PASS: Reference resolved using original URL.")

    response = registry.resolve_references(
        "See [S1] and [S2]."
    )

    assert response == (
        "See [S1](https://example.com/kia-ev6) "
        "and [S2](https://example.com/kia-ev6)."
    )

    print("PASS: Multiple references resolved.")

    assert registry.resolve_references("No references.") == "No references."
    print("PASS: Response without references preserved.")


def test_invalid_references():

    registry = SourceRegistry()
    registry.register_results([RESULT])

    cases = [
        ("Unknown identifier", "Estimated range [S99]."),
        ("Mixed identifiers", "See [S1] and [S99]."),
        ("Fabricated URL", "https://fabricated.example/review"),
        ("Direct registered URL", RESULT["href"]),
        ("HTTP URL", "http://example.com"),
        ("WWW URL", "www.example.com"),
        ("Invalid response type", None)
    ]

    for description, response in cases:

        try:
            registry.resolve_references(response)

        except ValueError:
            print(f"PASS: {description} rejected.")

        else:
            raise AssertionError(f"Expected rejection: {description}")


if __name__ == "__main__":

    test_source_registration()
    test_reference_resolution()
    test_invalid_references()

    print("\nAll source registry tests passed.")
