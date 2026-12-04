# Stax API documentation

Guides and generated API references for the Stax APIs. The site is a [Mintlify](https://mintlify.com) project configured in `docs.json`.

## Products

| Product | Guides | OpenAPI specification | Generated reference directory |
| --- | --- | --- | --- |
| Trust Accounting | `trust-accounting/` | `api-reference/trust-accounting/openapi.json` | `trust-accounting-api-reference` |
| Trust Accounting v2 | `trust-accounting-v2/` | `api-reference/trust-accounting-v2/openapi.public.json` | `trust-accounting-v2-api-reference` |
| CX | `cx/` | `api-reference/cx/swagger.json` | `cx-api-reference` |

The current spec lives in this repository. The v2 spec is vendored from `stax-ai/stax-api-v2`. The CX spec is vendored from `stax-ai/cx-api`. CX has a single guide, `cx/authentication`, that explains how to get an API key.

## Local preview

Install the Mintlify CLI and start it from this directory:

```bash
npm i -g mint
mint dev
```

The preview runs at `http://localhost:3000`.

## Update vendored specs

[vendir](https://carvel.dev/vendir/) config is `vendir.yml`. It vendors two specs:

- `api-reference/trust-accounting-v2/openapi.public.json` from `stax-ai/stax-api-v2` at `internal/server/openapi/openapi.public.json`.
- `api-reference/cx/swagger.json` from `stax-ai/cx-api` at `cmd/docs/swagger.json`.

```bash
./scripts/sync-specs.sh
```

The script runs `vendir sync`, then `scripts/patch_cx_swagger.py`. The upstream CX spec is Swagger 2.0, which Mintlify does not load. It also points at `localhost:8081` and does not define the `ApiKeyAuth` scheme its routes use. The patch script sets the host to `api.cx.stax.ai`, defines `ApiKeyAuth` as the `x-api-key` header, fills in empty response objects, and converts the result to OpenAPI 3.0 with `swagger2openapi`. Run the script instead of bare `vendir sync`, which would restore the unpatched Swagger 2.0 file.

Commit the updated specs and `vendir.lock.yml`. Do not edit vendored specs by hand; the next sync replaces them. Change the patch script instead.

## Checks

```bash
python3 -m json.tool docs.json >/dev/null
python3 -m json.tool api-reference/trust-accounting/openapi.json >/dev/null
python3 -m json.tool api-reference/trust-accounting-v2/openapi.public.json >/dev/null
python3 -m json.tool api-reference/cx/swagger.json >/dev/null
mint broken-links
```

## Add an API

1. Add `api-reference/<slug>/openapi.json`.
2. Add a guide directory, `<slug>/`, with `index`, `authentication`, `api-endpoints`, `data-model`, and `limits` pages. Describe only behavior that file defines.
3. Add a product in `docs.json` with **Guides** and **API Reference** tabs. Point the API Reference tab at the spec:

```json
{
  "product": "Example API",
  "description": "One sentence about this API.",
  "icon": "book-open",
  "tabs": [
    {
      "tab": "Guides",
      "groups": [
        {
          "group": "Getting started",
          "pages": ["index", "example/index", "example/authentication"]
        }
      ]
    },
    {
      "tab": "API Reference",
      "openapi": {
        "source": "api-reference/example/openapi.json",
        "directory": "example-api-reference"
      }
    }
  ]
}
```

`source` and `directory` have no leading slash, and `directory` is unique across products. Add a card on `index.mdx` that links to the new overview. For a spec that lives in another repository, add a `directories` entry to `vendir.yml` instead of committing a hand-copied file.
