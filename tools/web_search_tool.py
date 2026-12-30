import re
import math
from urllib.parse import urlsplit
import logging

import os
from dotenv import load_dotenv
from tavily import TavilyClient
from tavily.errors import (
    BadRequestError,
    ForbiddenError,
    InvalidAPIKeyError,
    MissingAPIKeyError,
    UsageLimitExceededError,
    TimeoutError as TavilyTimeoutError
)

from requests.exceptions import ConnectionError, HTTPError



MAX_QUERY_LENGTH = 500
MAX_RESULTS = 5
SEARCH_TIMEOUT = 10
MAX_TITLE_LENGTH = 200
MAX_URL_LENGTH = 2048
MAX_SNIPPET_LENGTH = 1500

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

def normalise_tavily_results(response: dict) -> list:

    if not isinstance(response, dict):
        raise ValueError("Invalid Tavily response structure.")

    results = response.get("results")

    if not isinstance(results, list):
        raise ValueError("Invalid Tavily results structure.")

    normalised_results = []

    for result in results:

        if not isinstance(result, dict):
            continue

        score = result.get("score")

        if type(score) not in (int, float):
            continue

        if not 0 <= score <= 1 or not math.isfinite(score):
            continue

        normalised_results.append({
            "title": result.get("title"),
            "href": result.get("url"),
            "body": result.get("content")
        })

    return validate_search_results(normalised_results)

def log_search_metadata(response: dict, accepted_count: int):

    request_id = response.get("request_id")
    response_time = response.get("response_time")

    if not isinstance(request_id, str) or not re.fullmatch(
        r"[a-fA-F0-9-]{36}", request_id
    ):
        request_id = "Unavailable"

    if (
        type(response_time) not in (int, float)
        or not math.isfinite(response_time)
        or response_time < 0
    ):
        response_time = "Unavailable"

    scores = []

    for result in response["results"]:

        if not isinstance(result, dict):
            continue

        score = result.get("score")

        if type(score) in (int, float) and 0 <= score <= 1:
            scores.append(round(score, 4))

    logging.getLogger(__name__).info(
        "Tavily request_id=%s response_time=%s "
        "received=%d accepted=%d scores=%s",
        request_id,
        response_time,
        len(response["results"]),
        accepted_count,
        scores[:MAX_RESULTS]
    )

def search_web(query: str) -> dict:

    query = validate_search_query(query)

    load_dotenv()
    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        raise ValueError("Tavily API key is not configured.")

    try:
        client = TavilyClient(api_key=api_key)

        response = client.search(
            query=query,
            search_depth="basic",
            max_results=MAX_RESULTS,
            include_answer=False,
            include_raw_content=False,
            timeout=SEARCH_TIMEOUT
        )

    except (
        BadRequestError,
        ForbiddenError,
        InvalidAPIKeyError,
        MissingAPIKeyError,
        UsageLimitExceededError,
        TavilyTimeoutError,
        ConnectionError,
        HTTPError
    ):
        return {
            "status": "service_failure",
            "reason": "External search is currently unavailable."
        }

    results = normalise_tavily_results(response)
    log_search_metadata(response, len(results))

    if not results:
        return {
            "status": "retryable_failure",
            "reason": "No usable search results. Reformulate the query before retrying."
        }

    return {"results": results}
