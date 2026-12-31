#!/usr/bin/env python3
"""Validate NetQ credentials without printing or logging secret material.

credentials.yaml is required to be JSON syntax, which is also valid YAML.
This avoids adding a YAML parser to the short-lived validation container.
"""
import json
import os
import ssl
import sys
import urllib.error
import urllib.request


def main() -> int:
    credentials_path = os.environ.get("NETQ_CREDENTIALS_FILE", "/creds/credentials.yaml")
    api_url = os.environ["NETQ_URL"].rstrip("/")
    login_path = os.environ.get("NETQ_LOGIN_PATH", "/api/netq/auth/v1/login")
    ca_cert_path = os.environ.get("NETQ_CA_CERT_PATH", "").strip()

    try:
        with open(credentials_path, "r", encoding="utf-8") as handle:
            credentials = json.load(handle)
        username = credentials["username"]
        password = credentials["password"]
        if not isinstance(username, str) or not username or not isinstance(password, str) or not password:
            raise ValueError("username and password must be non-empty strings")

        context = ssl.create_default_context(cafile=ca_cert_path or None)
        payload = json.dumps({"username": username, "password": password}).encode("utf-8")
        request = urllib.request.Request(
            api_url + "/" + login_path.lstrip("/"),
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, context=context, timeout=20) as response:
            if response.status != 200:
                print(f"NetQ authentication failed: HTTP {response.status}", file=sys.stderr)
                return 1
            body = json.loads(response.read().decode("utf-8"))
        if not isinstance(body, dict) or not (body.get("access_token") or body.get("token")):
            print("NetQ authentication failed: response did not contain a recognized token field", file=sys.stderr)
            return 1
        print("NetQ credentials validated successfully.")
        return 0
    except (KeyError, ValueError, OSError, json.JSONDecodeError, urllib.error.URLError, TimeoutError, ssl.SSLError) as exc:
        # Deliberately omit exception text: transport errors can contain request details.
        print(f"NetQ credential validation failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
