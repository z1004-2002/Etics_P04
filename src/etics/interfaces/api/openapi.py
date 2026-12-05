"""Exporte le contrat OpenAPI vers `docs/openapi.json` (`make openapi`)."""

import json
from pathlib import Path

from etics.interfaces.api.app import create_app

OPENAPI_PATH = Path(__file__).resolve().parents[4] / "docs" / "openapi.json"


def main() -> None:
    schema = create_app().openapi()
    OPENAPI_PATH.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
