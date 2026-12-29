import re
from ddgs import DDGS
from urllib.parse import urlsplit
import logging
from ddgs.exceptions import DDGSException

logging.getLogger("primp").setLevel(logging.WARNING)

MAX_QUERY_LENGTH = 500
MAX_RESULTS = 5
SEARCH_TIMEOUT = 10
MAX_TITLE_LENGTH = 200
MAX_URL_LENGTH = 2048
MAX_SNIPPET_LENGTH = 500

SENSITIVE_PATTERNS = {
    "email address": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "telephone number": r"(?<!\w)(?:\+44\s?|0044\s?|0)(?:\d[\s().-]?){9,10}(?!\w)",
    "UK postcode": r"\b(?:GIR\s?0AA|[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2})\b"
}

class SearchQueryValidationError(ValueError):
    pass

def validate_search_query(query: str) -> str:

    if not isinstance(query, str):
        raise SearchQueryValidationError("Search query must be a string.")

    query = query.strip()

    if not query:
        raise SearchQueryValidationError("Search query cannot be empty.")

    if len(query) > MAX_QUERY_LENGTH:
        raise SearchQueryValidationError("Search query exceeds maximum length.")

    for information_type, pattern in SENSITIVE_PATTERNS.items():
        if re.search(pattern, query, re.IGNORECASE):
            raise SearchQueryValidationError(
                f"Search query contains a potential {information_type}."
            )

    return query

def validate_search_results(results: list) -> list:

    if not isinstance(results, list):
        raise ValueError("Invalid search response structure.")

    validated_results = []

    for result in results:

        if not isinstance(result, dict):
            continue

        title = result.get("title")
        href = result.get("href")
        body = result.get("body")

        if not all(
            isinstance(value, str) and value.strip()
            for value in (title, href, body)
        ):
            continue

        title = title.strip()
        href = href.strip()
        body = body.strip()

        if len(href) > MAX_URL_LENGTH:
            continue

        if any(character.isspace() for character in href):
            continue

        try:
            parsed_url = urlsplit(href)

            if parsed_url.scheme not in ("http", "https"):
                continue

            if not parsed_url.hostname:
                continue

            if parsed_url.username or parsed_url.password:
                continue

            parsed_url.port

        except ValueError:
            continue

        validated_results.append({
            "title": title[:MAX_TITLE_LENGTH],
            "href": href,
            "body": body[:MAX_SNIPPET_LENGTH]
        })

        if len(validated_results) >= MAX_RESULTS:
            break

    return validated_results


def search_web(query: str) -> dict:

    query = validate_search_query(query)

    try:
        with DDGS(timeout=SEARCH_TIMEOUT) as client:
            results = client.text(
                query,
                region="uk-en",
                max_results=MAX_RESULTS,
                backend="duckduckgo"
            )

    except DDGSException as error:

        if str(error).strip() == "No results found.":
            return {
                "status": "retryable_failure",
                "reason": (
                    "External search returned no results. "
                    "Reformulate the query before retrying."
                )
            }

        return {
            "status": "service_failure",
            "reason": "External search is currently unavailable."
        }

    return {"results": validate_search_results(results)}
