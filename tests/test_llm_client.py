import importlib.util
import unittest
from pathlib import Path
from unittest import mock

import requests

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("llm_client", ROOT / "scripts" / "llm_client.py")
llm_client = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(llm_client)


class LLMClientAuthTest(unittest.TestCase):
    def test_auth_error_fails_fast_without_retries(self):
        llm = llm_client.LLM.__new__(llm_client.LLM)
        llm.accounts = [llm_client._Account("test", "bad-key", "https://example.invalid/v1", "test-model", 0)]
        llm._rr = 0
        response = mock.Mock(status_code=401)
        error = requests.HTTPError("unauthorized", response=response)
        with mock.patch.object(llm_client.requests, "post", side_effect=error) as post:
            with self.assertRaises(llm_client.LLMAuthError):
                llm.chat("hello", retries=4)
        self.assertEqual(post.call_count, 1)


if __name__ == "__main__":
    unittest.main()
