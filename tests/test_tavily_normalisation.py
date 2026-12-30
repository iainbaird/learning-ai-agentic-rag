from tools.web_search_tool import normalise_tavily_results


def test_valid_response():
    response = {
        "query": "Kia EV6 range",
        "results": [
            {
                "title": "Kia EV6 review",
                "url": "https://example.com/kia-ev6",
                "content": "Estimated driving range is 280 miles.",
                "score": 0.84,
                "raw_content": "Additional webpage content",
                "id": "test-001"
            }
        ],
        "request_id": "request-001"
    }

    results = normalise_tavily_results(response)

    assert results == [
        {
            "title": "Kia EV6 review",
            "href": "https://example.com/kia-ev6",
            "body": "Estimated driving range is 280 miles."
        }
    ]

    print("PASS: Response normalised and unnecessary fields excluded.")


def test_invalid_response():
    for response in (None, [], {}, {"results": None}, {"results": {}}):
        try:
            normalise_tavily_results(response)
        except ValueError:
            print("PASS: Invalid response rejected.")
        else:
            raise AssertionError("Invalid response accepted.")


def test_invalid_result():
    response = {
        "results": [
            None,
            {
                "title": "Invalid source",
                "url": "file:///private.txt",
                "content": "Invalid content",
                "score": 0.85
            },
            {
                "title": "Valid source",
                "url": "https://example.com",
                "content": "A" * 1600,
                "score": 0.80
            }
        ]
    }

    results = normalise_tavily_results(response)

    assert len(results) == 1
    assert results[0]["title"] == "Valid source"
    assert len(results[0]["body"]) == 1500

    print("PASS: Invalid results discarded and content limit enforced.")

def test_relevance_scores():

    valid_result = {
        "title": "Kia EV6 review",
        "url": "https://example.com",
        "content": "Vehicle review content."
    }

    for score in (0, 0.35, 0.81, 1):

        response = {
            "results": [{**valid_result, "score": score}]
        }

        results = normalise_tavily_results(response)

        assert len(results) == 1
        assert "score" not in results[0]

        print(f"PASS: Valid relevance score accepted: {score}")

    invalid_scores = (
        -0.1,
        1.2,
        "0.81",
        True,
        None,
        float("nan"),
        float("inf"),
        float("-inf")
    )

    for score in invalid_scores:

        response = {
            "results": [{**valid_result, "score": score}]
        }

        assert normalise_tavily_results(response) == []

        print(f"PASS: Invalid relevance score rejected: {score}")

    assert normalise_tavily_results(
        {"results": [valid_result]}
    ) == []

    print("PASS: Missing relevance score rejected.")

if __name__ == "__main__":
    test_valid_response()
    test_invalid_response()
    test_invalid_result()
    test_relevance_scores()

    print("\nAll Tavily normalisation tests passed.")