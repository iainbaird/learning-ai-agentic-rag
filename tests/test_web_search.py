import json
import logging

from tools.web_search_tool import search_web

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    force=True
)

if __name__ == "__main__":

    query = "Kia EV6 real-world driving range UK"

    result = search_web(query)

    print(json.dumps(result, indent=4, ensure_ascii=False))