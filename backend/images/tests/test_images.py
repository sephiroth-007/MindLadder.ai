"""Mocked HTTP tests for backend/images."""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

# Allow running from repo root or from backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import images  # noqa: E402


class TestImages(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        images.clear_cache()
        self.tmp = tempfile.TemporaryDirectory()
        self.cache_file = str(Path(self.tmp.name) / "cache.json")
        self.env_patch = patch.dict(
            os.environ,
            {"IMAGE_CACHE_FILE": self.cache_file, "PEXELS_API_KEY": ""},
        )
        self.env_patch.start()

    def tearDown(self) -> None:
        self.env_patch.stop()
        self.tmp.cleanup()

    async def test_success_wikimedia_and_cache(self) -> None:
        payload = {
            "query": {
                "pages": {
                    "1": {
                        "imageinfo": [
                            {
                                "thumburl": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Moon.jpg",
                                "extmetadata": {"Artist": {"value": "<b>NASA</b>"}},
                            }
                        ]
                    }
                }
            }
        }
        with patch("images._http_get_json", return_value=payload) as mock_http:
            res1 = await images.get_image("moon surface craters", source="wikimedia")
            self.assertFalse(res1["is_fallback"])
            self.assertEqual(res1["source"], "wikimedia")
            self.assertEqual(
                res1["url"], "https://upload.wikimedia.org/wikipedia/commons/a/a1/Moon.jpg"
            )
            self.assertIn("NASA", res1["credit"])
            self.assertEqual(mock_http.call_count, 1)

            # Second call hits cache without hitting network
            res2 = await images.get_image("moon surface craters")
            self.assertFalse(res2["is_fallback"])
            self.assertEqual(res2["source"], "cache")
            self.assertEqual(mock_http.call_count, 1)

    async def test_slow_timeout_returns_fallback(self) -> None:
        def slow_http(url: str, headers: dict, timeout_s: float) -> dict:
            time.sleep(0.5)
            return {}

        start = time.monotonic()
        with patch("images._http_get_json", side_effect=slow_http):
            res = await images.get_image("slow query", timeout_s=0.05)
        elapsed = time.monotonic() - start

        self.assertTrue(res["is_fallback"])
        self.assertEqual(res["source"], "fallback")
        self.assertTrue(res["url"].startswith("data:image/svg+xml"))
        self.assertLess(elapsed, 0.5)

    async def test_http_500_returns_fallback(self) -> None:
        with patch("images._http_get_json", side_effect=RuntimeError("HTTP 500")):
            res = await images.get_image("error query", timeout_s=1.0)

        self.assertTrue(res["is_fallback"])
        self.assertEqual(res["source"], "fallback")

    async def test_bad_host_rejected(self) -> None:
        bad_payload = {
            "query": {
                "pages": {
                    "1": {
                        "imageinfo": [
                            {"thumburl": "https://evil.example.com/bad.jpg"}
                        ]
                    }
                }
            }
        }
        with patch("images._http_get_json", return_value=bad_payload):
            res = await images.get_image("bad host query", timeout_s=1.0)

        self.assertTrue(res["is_fallback"])
        self.assertEqual(res["source"], "fallback")

    async def test_empty_results_returns_fallback(self) -> None:
        with patch("images._http_get_json", return_value={}):
            res = await images.get_image("empty query", timeout_s=1.0)

        self.assertTrue(res["is_fallback"])
        self.assertEqual(res["source"], "fallback")


if __name__ == "__main__":
    unittest.main()

