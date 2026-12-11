"""Extract example responses from the MAGMA Postman collection into tests/fixtures/.

Run from the backend folder:  uv run python scripts/extract_fixtures.py

Each example becomes one file named after the endpoint path and the status code,
e.g. ``volcano_var_code__200.json``. ``tests/fixtures/index.json`` maps every file
to its folder, request name, method and URL. Tests never call the live API.
"""

import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
COLLECTION = BACKEND / "docs" / "api" / "magma-api.postman_collection.json"
OUT = BACKEND / "tests" / "fixtures"


def slug_for(raw_url: str) -> str:
    path = raw_url.replace("{{url}}", "").split("?", 1)[0]
    path = re.sub(r"^/api/(v2/)?", "", path)
    path = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "id", path)
    path = re.sub(r"/\d+(?=/|$)", "/id", path)
    path = path.replace(":", "")
    return re.sub(r"[^a-zA-Z0-9]+", "_", path).strip("_").lower()


def walk(items, folder=()):
    for item in items:
        if "item" in item:
            yield from walk(item["item"], (*folder, item["name"]))
        else:
            yield folder, item


def main() -> int:
    collection = json.loads(COLLECTION.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    index = {}
    for folder, item in walk(collection["item"]):
        request = item["request"]
        url = request["url"]["raw"] if isinstance(request["url"], dict) else request["url"]
        base = slug_for(url)
        for response in item.get("response", []):
            body = response.get("body") or ""
            code = response.get("code", "na")
            try:
                parsed = json.loads(body)
                ext, text = "json", json.dumps(parsed, ensure_ascii=False, indent=2)
            except ValueError:
                ext, text = ("xml" if body.lstrip().startswith("<") else "txt"), body
            name = f"{base}__{code}.{ext}"
            n = 2
            while name in index:  # two examples with the same path and code
                name = f"{base}__{code}_{n}.{ext}"
                n += 1
            (OUT / name).write_text(text, encoding="utf-8")
            index[name] = {
                "folder": "/".join(folder),
                "request": item["name"],
                "example": response.get("name"),
                "method": request["method"],
                "url": url,
                "status": code,
            }
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(index)} fixtures to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
