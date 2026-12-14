"""Loads API keys, tokens, webhooks and DB credentials from a JSON file kept outside the repo.

Lookup order:
  1. the file named by the HEDGING_SECRETS_FILE environment variable
  2. ~/.hedging_secrets/secrets_config.json
  3. secrets_config.json at the repo root (placeholders only: "ENTER YOUR KEY HERE")

To run the code, copy secrets_config.json to ~/.hedging_secrets/ and fill in your own values.
"""
import json
import os
from pathlib import Path

_REPO_TEMPLATE = Path(__file__).resolve().parent.parent / "secrets_config.json"
_CANDIDATES = [
    os.environ.get("HEDGING_SECRETS_FILE"),
    Path.home() / ".hedging_secrets" / "secrets_config.json",
    _REPO_TEMPLATE,
]


def _load():
    for path in _CANDIDATES:
        if path and Path(path).is_file():
            with open(path, encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError("No secrets_config.json found; see Futures_Statistics/secrets_config.py")


SECRETS = _load()
