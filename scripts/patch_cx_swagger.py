#!/usr/bin/env python3
"""Patch the vendored CX Swagger document for publication.

The upstream swag output defines a localhost host and omits the ApiKeyAuth
security scheme that most routes reference. `vendir sync` replaces the file on
every run, so this script reapplies the corrections. It is idempotent.
"""

import json
import sys
from pathlib import Path

SPEC = Path(__file__).resolve().parent.parent / "api-reference" / "cx" / "swagger.json"

HOST = "api.cx.stax.ai"

API_KEY_AUTH = {
    "description": "CX API key. Create one in CX under Settings → Advanced → API Keys.",
    "in": "header",
    "name": "x-api-key",
    "type": "apiKey",
}


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))

    spec["host"] = HOST
    spec["schemes"] = ["https"]
    spec.setdefault("securityDefinitions", {})["ApiKeyAuth"] = API_KEY_AUTH

    # Keep key order and four-space indent to stay close to the upstream formatting.
    SPEC.write_text(
        json.dumps(spec, indent=4, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
