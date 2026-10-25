import os
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from Deng_Enxi.Functions.gofile import (
    extract_servers,
    extract_download_url,
    upload_to_gofile,
)


class AsyncContextManagerMock:
    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self.response

    async def __aexit__(self, exc_type, exc, tb):
        pass


class TestGofile(unittest.TestCase):

    def test_extract_servers_various_models(self):
        # Model 1: Standard servers array with dicts
        data1 = {
            "status": "ok",
            "data": {
                "servers": [
                    {"name": "store1", "zone": "eu"},
                    {"name": "store2", "zone": "na"},
                ]
            },
        }
        self.assertEqual(extract_servers(data1), ["store1", "store2"])

        # Model 2: serversAllZone array
        data2 = {
            "status": "ok",
            "data": {
                "serversAllZone": [
                    {"name": "store-eu-1", "zone": "eu"},
                    {"id": "store-na-1"},
                ]
            },
        }
        self.assertEqual(extract_servers(data2), ["store-eu-1", "store-na-1"])

        # Model 3: Array of string server names
        data3 = {
            "status": "ok",
            "data": {
                "servers": ["srv1", "srv2"]
            },
        }
        self.assertEqual(extract_servers(data3), ["srv1", "srv2"])

        # Model 4: Single server dict or string
        data4 = {
            "status": "ok",
            "data": {
                "server": {"host": "srv-host-1"}
            },
        }
        self.assertEqual(extract_servers(data4), ["srv-host-1"])

    def test_extract_download_url_models(self):
        # Case 1: downloadPage field
        upload1 = {"status": "ok", "data": {"downloadPage": "https://gofile.io/d/abc123"}}
        self.assertEqual(extract_download_url(upload1), "https://gofile.io/d/abc123")

        # Case 2: filePage field
        upload2 = {"status": "ok", "data": {"filePage": "https://gofile.io/d/xyz789"}}
        self.assertEqual(extract_download_url(upload2), "https://gofile.io/d/xyz789")

        # Case 3: parentFolderCode fallback
        upload3 = {"status": "ok", "data": {"parentFolderCode": "code123"}}
        self.assertEqual(extract_download_url(upload3), "https://gofile.io/d/code123")

        # Case 4: code fallback
        upload4 = {"status": "ok", "data": {"code": "code456"}}
        self.assertEqual(extract_download_url(upload4), "https://gofile.io/d/code456")

    @patch("Deng_Enxi.Functions.gofile.aiohttp.ClientSession")
    def test_upload_to_gofile_fallback_and_success(self, mock_session_cls):
        async def run_test():
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp.write(b"dummy data")
                tmp_path = tmp.name

            try:
                # Mock aiohttp session
                mock_session = MagicMock()
                mock_session_cls.return_value = AsyncContextManagerMock(mock_session)

                # GET servers response
                mock_get_resp = MagicMock()
                mock_get_resp.raise_for_status = MagicMock()
                mock_get_resp.json = AsyncMock(return_value={
                    "status": "ok",
                    "data": {
                        "servers": [{"name": "server-fail"}, {"name": "server-pass"}]
                    }
                })

                mock_session.get.return_value = AsyncContextManagerMock(mock_get_resp)

                # POST upload responses for server-fail and server-pass
                mock_post_resp_fail = MagicMock()
                mock_post_resp_fail.raise_for_status = MagicMock(side_effect=Exception("HTTP Error 500"))

                mock_post_resp_pass = MagicMock()
                mock_post_resp_pass.raise_for_status = MagicMock()
                mock_post_resp_pass.json = AsyncMock(return_value={
                    "status": "ok",
                    "data": {"downloadPage": "https://gofile.io/d/success"}
                })

                mock_session.post.side_effect = [
                    AsyncContextManagerMock(mock_post_resp_fail),
                    AsyncContextManagerMock(mock_post_resp_pass),
                ]

                # Mock Telegram message
                mock_message = AsyncMock()

                url = await upload_to_gofile(tmp_path, mock_message)
                self.assertEqual(url, "https://gofile.io/d/success")
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

        import asyncio
        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
