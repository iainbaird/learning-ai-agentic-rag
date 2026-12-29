import re

class SourceRegistry:
   

    def __init__(self):
        self.sources = {}

    def register_results(self, results: list) -> list:

        registered_results = []

        for result in results:

            source_id = f"S{len(self.sources) + 1}"

            self.sources[source_id] = {
                "title": result["title"],
                "href": result["href"]
            }

            registered_results.append({
                "source_id": source_id,
                "title": result["title"],
                "body": result["body"]
            })

        return registered_results

    def resolve_references(self, response: str) -> str:

        if not isinstance(response, str):
            raise ValueError("Invalid response type.")

        if re.search(r"https?://|www\.", response, re.IGNORECASE):
            raise ValueError("Unauthorised URL in response.")

        def replace_reference(match):

            source_id = match.group(1)

            if source_id not in self.sources:
                raise ValueError("Unknown source identifier.")

            source = self.sources[source_id]

            return f"[{source_id}]({source['href']})"

        return re.sub(
            r"\[(S\d+)\]",
            replace_reference,
            response
        )
