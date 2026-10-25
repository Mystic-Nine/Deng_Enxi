import os
import aiofiles

MAX_SPLIT_SIZE = 2000000000  # 2 GB limit (approx 1.86 GiB)

async def split_file_if_needed(file_path: str, max_size: int = MAX_SPLIT_SIZE) -> list[str]:
    """
    Checks if a file exceeds max_size (default ~2GB).
    If it does, splits the file into multiple parts: filename.part001, filename.part002, ...
    Returns a list of split file paths (or [file_path] if no split was necessary).
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    file_size = os.path.getsize(file_path)
    if file_size <= max_size:
        return [file_path]

    dir_name, base_name = os.path.split(file_path)
    parts = []

    # Calculate total parts
    part_num = 1
    buffer_size = 10 * 1024 * 1024  # 10 MB chunk read buffer

    async with aiofiles.open(file_path, "rb") as infile:
        while True:
            part_filename = f"{base_name}.part{part_num:03d}"
            part_path = os.path.join(dir_name, part_filename)
            bytes_written = 0

            async with aiofiles.open(part_path, "wb") as outfile:
                while bytes_written < max_size:
                    chunk_to_read = min(buffer_size, max_size - bytes_written)
                    chunk = await infile.read(chunk_to_read)
                    if not chunk:
                        break
                    await outfile.write(chunk)
                    bytes_written += len(chunk)

            if bytes_written == 0:
                # If nothing was written in this part, remove it and break
                if os.path.exists(part_path):
                    os.remove(part_path)
                break

            parts.append(part_path)
            part_num += 1

    return parts
