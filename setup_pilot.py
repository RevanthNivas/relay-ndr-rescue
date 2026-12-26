"""Run on a private terminal, once. Generates credentials for your hosting settings."""

import secrets

from tms import Client

if __name__ == "__main__":
    print("Keep these deployment settings private. Do not paste them into GitHub.")
    key = Client("bootstrap").call("sandbox/tenants", {"name": "Relay delivery desk"})[
        "api_key"
    ]
    print("TMS_API_KEY=" + key)
    print("OPS_TOKEN=" + secrets.token_urlsafe(32))
    print("ENABLE_EVAL=1\nDEMO_MODE=0\nHOST=0.0.0.0")
