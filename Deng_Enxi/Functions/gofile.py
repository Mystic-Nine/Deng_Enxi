import os
import time
import asyncio
import aiohttp
import mimetypes
import logging

logger = logging.getLogger(__name__)


def extract_servers(data):
    """
    Extracts server names from various Gofile server API response structures/models.
    Handles response dict formats with 'data' -> 'servers' or 'serversAllZone',
    or direct list of strings/dicts, or dicts with key 'name', 'id', 'host', etc.
    """
    servers = []
    if not isinstance(data, dict):
        return servers

    data_content = data.get("data", {})
    if not isinstance(data_content, dict):
        return servers

    # Try different potential keys where servers might be stored
    raw_servers = (
        data_content.get("servers") or
        data_content.get("serversAllZone") or
        data_content.get("server") or
        []
    )

    if isinstance(raw_servers, (str, dict)):
        raw_servers = [raw_servers]

    if isinstance(raw_servers, list):
        for item in raw_servers:
            server_name = None
            if isinstance(item, str):
                server_name = item
            elif isinstance(item, dict):
                server_name = item.get("name") or item.get("id") or item.get("host") or item.get("server")

            if server_name and server_name not in servers:
                servers.append(server_name)

    return servers


def extract_download_url(upload_data):
    """
    Extracts download URL from upload response data across different response schemas/models.
    """
    if not isinstance(upload_data, dict):
        return None

    res_data = upload_data.get("data", {})
    if not isinstance(res_data, dict):
        return None

    download_url = res_data.get("downloadPage") or res_data.get("filePage") or res_data.get("url")
    if download_url:
        return download_url

    code = res_data.get("parentFolderCode") or res_data.get("code") or res_data.get("id")
    if code:
        return f"https://gofile.io/d/{code}"

    return None


async def upload_to_gofile(file_path, message=None, start_time=None):
    """
    Uploads a file to Gofile and returns the download link.
    Supports all Gofile server response models and retries across available servers.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        if message:
            try:
                await message.edit_text("Initializing Gofile upload...")
            except Exception:
                pass

        async with aiohttp.ClientSession() as session:
            # 1. Fetch available servers
            async with session.get("https://api.gofile.io/servers") as server_resp:
                server_resp.raise_for_status()
                data = await server_resp.json()

            servers = extract_servers(data)
            if not servers:
                raise Exception("Failed to fetch valid Gofile servers.")

            if message:
                try:
                    await message.edit_text(f"Uploading {os.path.basename(file_path)} to Gofile...")
                except Exception:
                    pass

            content_type, _ = mimetypes.guess_type(file_path)
            if not content_type:
                content_type = "application/octet-stream"

            file_name = os.path.basename(file_path)
            last_exception = None

            # 2. Try uploading to servers in order until one succeeds
            for server in servers:
                url = f"https://{server}.gofile.io/contents/uploadfile"
                try:
                    data_form = aiohttp.FormData()
                    with open(file_path, 'rb') as f:
                        data_form.add_field(
                            'file',
                            f,
                            filename=file_name,
                            content_type=content_type
                        )

                        async with session.post(url, data=data_form) as upload_resp:
                            upload_resp.raise_for_status()
                            upload_data = await upload_resp.json()

                            if isinstance(upload_data, dict) and upload_data.get("status") == "ok":
                                download_url = extract_download_url(upload_data)
                                if download_url:
                                    return download_url

                            last_exception = Exception(f"Server {server} response invalid: {upload_data}")
                except Exception as e:
                    logger.warning(f"Upload to Gofile server {server} failed: {e}")
                    last_exception = e

            raise last_exception or Exception("All Gofile servers failed.")

    except Exception as e:
        raise Exception(f"Gofile upload error: {e}")
