import importlib.util
import io
import json
import os
import ssl
import sys
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "netq_validator", "deploy/netq-preflight/files/validate_netq_credentials.py"
)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b'{"access_token":"test-token"}'


class NetQValidatorTests(unittest.TestCase):
    def test_success_does_not_print_token_or_credentials(self):
        with patch.dict(os.environ, {
            "NETQ_CREDENTIALS_FILE": "/tmp/credentials.json",
            "NETQ_URL": "https://netq.invalid",
            "NETQ_LOGIN_PATH": "/api/login",
            "NETQ_CA_CERT_PATH": "",
        }), patch("builtins.open", return_value=io.StringIO(
            json.dumps({"username": "private-user", "password": "private-pass"})
        )), patch.object(validator.urllib.request, "urlopen", return_value=FakeResponse()) as urlopen, patch("sys.stdout", new_callable=io.StringIO) as stdout:
            result = validator.main()
        self.assertEqual(result, 0)
        self.assertNotIn("private-user", stdout.getvalue())
        self.assertNotIn("private-pass", stdout.getvalue())
        self.assertNotIn("test-token", stdout.getvalue())
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://netq.invalid/api/login")
        self.assertEqual(json.loads(request.data), {
            "username": "private-user", "password": "private-pass"
        })

    def test_rejects_response_without_token(self):
        response = FakeResponse()
        response.read = lambda: b'{"status":"ok"}'
        with patch.dict(os.environ, {
            "NETQ_CREDENTIALS_FILE": "/tmp/credentials.json",
            "NETQ_URL": "https://netq.invalid",
            "NETQ_LOGIN_PATH": "/api/login",
            "NETQ_CA_CERT_PATH": "",
        }), patch("builtins.open", return_value=io.StringIO(
            '{"username":"user","password":"pass"}'
        )), patch.object(validator.urllib.request, "urlopen", return_value=response), patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(validator.main(), 1)

    def test_rejects_malformed_credentials(self):
        with patch.dict(os.environ, {
            "NETQ_CREDENTIALS_FILE": "/tmp/credentials.json",
            "NETQ_URL": "https://netq.invalid",
        }), patch("builtins.open", return_value=io.StringIO("not-json")), patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(validator.main(), 1)


if __name__ == "__main__":
    unittest.main()
