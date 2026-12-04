#!/usr/bin/env python3
"""Prepare the vendored CX spec for Mintlify.

The upstream swag output is Swagger 2.0 and has two problems:

- It points at localhost:8081 instead of the public API host.
- It does not define the ApiKeyAuth security scheme that most routes use.

Mintlify loads only OpenAPI 3.x, so the file also has to be converted. This
script patches the host and auth scheme, then converts the result to OpenAPI
3.0 with swagger2openapi.

`vendir sync` overwrites the file with the upstream Swagger 2.0 document, so
run this script after every sync (scripts/sync-specs.sh does both). The path
filter runs on every invocation, including when the file is already OpenAPI 3.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SPEC = Path(__file__).resolve().parent.parent / "api-reference" / "cx" / "swagger.json"

HOST = "api.cx.stax.ai"

# Pinned so the conversion output is reproducible.
CONVERTER = "swagger2openapi@7.0.8"

API_KEY_AUTH = {
    "description": "CX API key. Create one in CX under Settings → Advanced → API Keys.",
    "in": "header",
    "name": "x-api-key",
    "type": "apiKey",
}


HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch"}

# Some upstream operations have no @Success or @Failure annotations, so swag
# emits an empty responses object. OpenAPI 3 requires at least one response.
EMPTY_RESPONSES_DESCRIPTION = "No response is documented for this operation upstream."


def patch_swagger2(spec: dict) -> dict:
    spec["host"] = HOST
    spec["schemes"] = ["https"]
    spec.setdefault("securityDefinitions", {})["ApiKeyAuth"] = API_KEY_AUTH

    for path_item in spec.get("paths", {}).values():
        for method, operation in path_item.items():
            if method in HTTP_METHODS and operation.get("responses") == {}:
                operation["responses"] = {
                    "default": {"description": EMPTY_RESPONSES_DESCRIPTION}
                }
    return spec


def convert_to_openapi3(spec: dict) -> None:
    """Convert a patched Swagger 2.0 document to OpenAPI 3.0 in place at SPEC."""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "swagger2.json"
        src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        subprocess.run(
            [
                "npx",
                "-y",
                CONVERTER,
                "--patch",  # fixes upstream issues such as unmarked path parameters
                "--outfile",
                str(SPEC),
                str(src),
            ],
            check=True,
        )


# Route groups that are not published in the public API reference. A prefix
# matches the group itself and everything below it.
HIDDEN_PATH_PREFIXES = (
    "/chat",
    "/hooks",
    "/webhooks",
    "/oauth2",
    "/internal/support",
    "/team",
    "/iam",
    "/sys",
    "/developers",
    "/admin",
    "/analytics",
    "/health",
    "/oauth",
    "/community",
)

# Operations carrying one of these tags are dropped even when their path is
# outside the prefixes above. The misc tag, for example, covers /_changelog,
# /demo, /render, and /{app}/{os}/_version as well as /misc.
HIDDEN_TAGS = frozenset({"misc", "auto", "email", "community", "cp", "track"})


def is_hidden_path(path: str) -> bool:
    return any(path == p or path.startswith(p + "/") for p in HIDDEN_PATH_PREFIXES)


def hide_paths(spec: dict) -> dict:
    kept = {}
    for path, path_item in spec["paths"].items():
        if is_hidden_path(path):
            continue
        operations = {
            method: operation
            for method, operation in path_item.items()
            if not (
                method in HTTP_METHODS
                and HIDDEN_TAGS.intersection(operation.get("tags") or [])
            )
        }
        if any(method in HTTP_METHODS for method in operations):
            kept[path] = operations
    spec["paths"] = kept
    return spec


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))

    if spec.get("swagger") == "2.0":
        convert_to_openapi3(patch_swagger2(spec))
        spec = json.loads(SPEC.read_text(encoding="utf-8"))
    elif not str(spec.get("openapi", "")).startswith("3."):
        print(f"Unsupported spec version in {SPEC}: {spec.get('swagger')!r}", file=sys.stderr)
        return 1

    # Runs on every invocation so the output stays the same whether or not the
    # file was just converted.
    hide_paths(spec)
    SPEC.write_text(json.dumps(spec, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
