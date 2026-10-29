import os
import time
import pickle
import asyncio
import logging
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from Deng_Enxi.Database.rename_db import rename_db
from Deng_Enxi.Functions.auto_rename_utils import progress_for_pyrogram, humanbytes

rexbots = rename_db
logger = logging.getLogger(__name__)

async def is_gdrive_configured(user_id: int) -> bool:
    """Checks whether token.pickle and gdrive_id are configured for the user/bot."""
    try:
        gdrive_id = await rexbots.get_gdrive_id(user_id)
        if not gdrive_id:
            return False

        has_token = os.path.exists("token.pickle")
        if not has_token:
            token_bytes = await rexbots.get_token_pickle()
            if token_bytes:
                has_token = True

        return bool(gdrive_id and has_token)
    except Exception as e:
        logger.error(f"Error checking GDrive configuration: {e}")
        return False


def _get_credentials():
    creds = None
    if os.path.exists("token.pickle"):
        try:
            with open("token.pickle", "rb") as token:
                creds = pickle.load(token)
        except Exception as e:
            logger.error(f"Failed to load token.pickle: {e}")

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            with open("token.pickle", "wb") as token:
                pickle.dump(creds, token)
        except Exception as e:
            logger.error(f"Failed to refresh credentials: {e}")

    return creds


def _upload_file_sync(file_path, gdrive_id, progress_callback=None):
    creds = _get_credentials()
    if not creds:
        raise RuntimeError("Google Drive token credentials not found or invalid.")

    service = build("drive", "v3", credentials=creds)

    file_name = os.path.basename(file_path)
    file_metadata = {"name": file_name}
    if gdrive_id:
        file_metadata["parents"] = [gdrive_id]

    media = MediaFileUpload(file_path, resumable=True)
    request = service.files().create(body=file_metadata, media_body=media, fields="id, webViewLink, webContentLink")

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status and progress_callback:
            progress_callback(status.resumable_progress, status.total_size)

    file_id = response.get("id")
    web_link = response.get("webViewLink") or f"https://drive.google.com/file/d/{file_id}/view"

    # Attempt to set permissions to anyone with link (optional)
    try:
        service.permissions().create(
            fileId=file_id,
            body={"role": "reader", "type": "anyone"},
            fields="id"
        ).execute()
    except Exception as e:
        logger.warning(f"Failed to set file permission: {e}")

    return web_link


async def upload_to_gdrive(file_path: str, user_id: int, message=None, start_time=None) -> str:
    """
    Uploads a file to Google Drive and returns the web link.
    """
    if not os.path.exists("token.pickle"):
        token_bytes = await rexbots.get_token_pickle()
        if token_bytes:
            with open("token.pickle", "wb") as f:
                f.write(token_bytes)

    gdrive_id = await rexbots.get_gdrive_id(user_id)
    if not gdrive_id:
        raise RuntimeError("Google Drive Folder ID is not configured.")

    if not start_time:
        start_time = time.time()

    loop = asyncio.get_event_loop()

    def sync_progress(uploaded, total):
        if message:
            asyncio.run_coroutine_threadsafe(
                progress_for_pyrogram(
                    current=int(uploaded),
                    total=int(total),
                    ud_type="Uploading to GDrive",
                    message=message,
                    start=start_time
                ),
                loop
            )

    web_link = await loop.run_in_executor(
        None, _upload_file_sync, file_path, gdrive_id, sync_progress
    )

    return web_link
