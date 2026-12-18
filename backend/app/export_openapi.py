"""Export the implemented FastAPI contract for Swagger."""

import argparse
import json
from pathlib import Path

from app.main import app

OUTPUT = Path(__file__).resolve().parents[1] / "openapi.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the checked-in contract is stale")
    args = parser.parse_args()
    schema = json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.is_file() and OUTPUT.read_text(encoding="utf-8") == schema:
            return 0
        print("OpenAPI export is stale. Run python -m app.export_openapi.")
        return 1
    OUTPUT.write_text(schema, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
