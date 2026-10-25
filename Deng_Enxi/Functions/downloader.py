import os
import re
import time
import mimetypes
import asyncio
import aiohttp
import aiofiles
from urllib.parse import urlsplit, unquote

def extract_filename_from_headers_or_url(url: str, headers: dict) -> str:
    """
    Extracts filename from HTTP headers (Content-Disposition) or URL.
    """
    filename = None
    content_disposition = headers.get("Content-Disposition", "") or headers.get("content-disposition", "")

    if content_disposition:
        # Check filename* (RFC 5987 / RFC 6266)
        match_star = re.search(r"filename\*\s*=\s*(?:[^\n;']+'[^\n;']*')?([^\n;]+)", content_disposition, re.IGNORECASE)
        if match_star:
            raw = match_star.group(1).strip('"\' ')
            filename = unquote(raw)

        if not filename:
            match = re.search(r'filename\s*=\s*"?([^";\n]+)"?', content_disposition, re.IGNORECASE)
            if match:
                filename = unquote(match.group(1).strip('"\' '))

    if not filename:
        parsed_path = urlsplit(url).path
        basename = os.path.basename(parsed_path)
        if basename and basename != "/":
            filename = unquote(basename)

    if filename:
        # Remove query params or unsafe chars if any remain
        filename = filename.split("?")[0].split("#")[0]
        filename = re.sub(r'[\\/*?:"<>|]', '_', filename)

    if not filename or filename in [".", ".."]:
        filename = "downloaded_file"

    # If filename has no extension, guess from Content-Type
    if "." not in filename:
        content_type = headers.get("Content-Type", "") or headers.get("content-type", "")
        if content_type:
            clean_type = content_type.split(";")[0].strip()
            ext = mimetypes.guess_extension(clean_type)
            if ext:
                if ext == ".jpe":
                    ext = ".jpg"
                filename += ext

    return filename

async def _download_chunk(session: aiohttp.ClientSession, url: str, start: int, end: int, file_path: str, progress_ctx: dict):
    """
    Worker task to download a specific byte range of a file.
    """
    headers = {"Range": f"bytes={start}-{end}"}
    chunk_read_size = 1024 * 1024  # 1 MB read buffer

    async with session.get(url, headers=headers, allow_redirects=True) as response:
        if response.status != 206:
            raise Exception(f"Range request failed with status {response.status}")

        async with aiofiles.open(file_path, "rb+") as f:
            await f.seek(start)
            async for chunk in response.content.iter_chunked(chunk_read_size):
                await f.write(chunk)
                chunk_len = len(chunk)
                async with progress_ctx["lock"]:
                    progress_ctx["downloaded"] += chunk_len
                    downloaded = progress_ctx["downloaded"]
                    total_size = progress_ctx["total_size"]
                    progress = progress_ctx["progress"]
                    progress_args = progress_ctx["progress_args"]

                if progress and callable(progress):
                    try:
                        res = progress(downloaded, total_size, *progress_args)
                        if asyncio.iscoroutine(res):
                            await res
                    except Exception:
                        pass

async def download_http_file(url: str, dest_dir: str = "downloads", custom_filename: str = None, progress=None, progress_args=()) -> str:
    """
    Downloads a file from direct HTTP/HTTPS URL asynchronously using multi-connection chunking for maximum speed.
    Falls back to single-connection stream download if server doesn't support ranges.
    Returns the relative/absolute path to the downloaded file.
    """
    os.makedirs(dest_dir, exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    # High speed timeout and TCP connector optimization
    connector = aiohttp.TCPConnector(limit=32, ttl_dns_cache=300, enable_cleanup_closed=True)
    timeout = aiohttp.ClientTimeout(total=None, connect=60, sock_read=60)

    async with aiohttp.ClientSession(headers=headers, connector=connector, timeout=timeout) as session:
        # First test HEAD or GET request to extract total size & range capabilities
        async with session.get(url, allow_redirects=True) as response:
            if response.status != 200:
                raise Exception(f"HTTP download failed with status code {response.status}")

            total_size = int(response.headers.get("Content-Length", 0) or response.headers.get("content-length", 0))
            accept_ranges = response.headers.get("Accept-Ranges", "") or response.headers.get("accept-ranges", "")
            supports_ranges = (accept_ranges.lower() == "bytes") or ("bytes" in accept_ranges.lower())

            if custom_filename:
                filename = custom_filename
            else:
                filename = extract_filename_from_headers_or_url(url, dict(response.headers))

            file_path = os.path.join(dest_dir, filename)

            # Check if multi-part concurrent range download is viable (> 5 MB and supports ranges)
            num_connections = 16
            min_split_size = 5 * 1024 * 1024  # 5 MB

            if supports_ranges and total_size >= min_split_size:
                try:
                    # Pre-allocate file size
                    async with aiofiles.open(file_path, "wb") as f:
                        await f.seek(total_size - 1)
                        await f.write(b"\0")

                    part_size = total_size // num_connections
                    tasks = []
                    progress_ctx = {
                        "downloaded": 0,
                        "total_size": total_size,
                        "progress": progress,
                        "progress_args": progress_args,
                        "lock": asyncio.Lock()
                    }

                    for i in range(num_connections):
                        start = i * part_size
                        end = total_size - 1 if i == num_connections - 1 else (start + part_size - 1)
                        task = _download_chunk(session, url, start, end, file_path, progress_ctx)
                        tasks.append(task)

                    await asyncio.gather(*tasks)
                    return file_path
                except Exception as e:
                    # Fallback to single connection if range downloading encountered an error
                    pass

            # Fallback single connection download with larger chunk buffer (1 MB)
            downloaded = 0
            chunk_size = 1024 * 1024  # 1 MB chunk read buffer

            async with aiofiles.open(file_path, "wb") as f:
                async for chunk in response.content.iter_chunked(chunk_size):
                    await f.write(chunk)
                    downloaded += len(chunk)

                    if progress and callable(progress):
                        try:
                            res = progress(downloaded, total_size, *progress_args)
                            if asyncio.iscoroutine(res):
                                await res
                        except Exception:
                            pass

            return file_path
