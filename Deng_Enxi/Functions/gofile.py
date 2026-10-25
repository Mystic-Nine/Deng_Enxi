import os
import time
import asyncio
import aiohttp
import mimetypes

async def upload_to_gofile(file_path, message, start_time):
    """
    Uploads a file to Gofile and returns the download link.
    """
    try:
        await message.edit_text("Initializing Gofile upload...")

        async with aiohttp.ClientSession() as session:
            # 1. Get the best server
            async with session.get("https://api.gofile.io/servers") as server_resp:
                server_resp.raise_for_status()
                data = await server_resp.json()
                if data["status"] != "ok":
                    raise Exception("Failed to fetch gofile servers.")

                server = data["data"]["servers"][0]["name"]

            # 2. Upload file
            await message.edit_text(f"Uploading {os.path.basename(file_path)} to Gofile...")
            url = f"https://{server}.gofile.io/contents/uploadfile"

            content_type, _ = mimetypes.guess_type(file_path)
            if not content_type:
                content_type = "application/octet-stream"

            file_name = os.path.basename(file_path)

            data = aiohttp.FormData()
            with open(file_path, 'rb') as f:
                data.add_field('file',
                               f,
                               filename=file_name,
                               content_type=content_type)

                async with session.post(url, data=data) as upload_resp:
                    upload_resp.raise_for_status()
                    upload_data = await upload_resp.json()

                    if upload_data["status"] != "ok":
                        raise Exception("Gofile upload failed: " + str(upload_data))

                    download_url = upload_data["data"]["downloadPage"]
                    return download_url

    except Exception as e:
        raise Exception(f"Gofile upload error: {e}")
